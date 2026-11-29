"""Replay pinned Stage 0 artifacts without invoking either client."""
import hashlib
import json
import math
import platform
import sys
from collections import defaultdict
from pathlib import Path

try:
    from . import replay, report
except ImportError:
    import replay
    import report

ROOT = Path(__file__).resolve().parent
SCORER_REVISION = "8417eca5ed995809cff804b5d8ffa6b0d0fe8fbb"
PINS = {
    "runs/targeted-read.json": "ab2a56aad015283f2850de1c82a76d70b8f0e30fd1dd14d58b1b29e1d45ba58d",
    "runs/native-pilot.json": "8d5f2131e05d0bea180d7f0510ee3f502e83fedf780363bcbb352b4f1d135d14",
    "questions.json": "521bdcd99a7d2fb99916918a04cbd47aefd8c1978fe0d0bef8e96a1f2bebc5e3",
    "replay.py": "cf5585fcc45c93d6518f879108bdba73645a9f20cbb96fa173309dc63f77ec55",
    "report.py": "d3fe406c368ad788a51beee686cfd3cc6ea872abea094e479cff73e91e20b42b",
}


def rate(values, successes):
    if not successes or any(v is None for v in values):
        return None
    return round(math.fsum(values) / successes, 10)


def normalized_usage(row):
    if row['version'] != 'codex-cli 0.162.1' or row['client'] != 'codex' or row['process_status'] != 0:
        return None
    usage = row['native_usage']
    required = ('input_tokens', 'output_tokens')
    if (not usage or any(usage.get(key) is None for key in required)
            or not (usage['input_tokens'] or usage['output_tokens'])):
        return None
    cached = usage.get('cached_input_tokens')
    return dict(total=usage['input_tokens'] + usage['output_tokens'],
                input=usage['input_tokens'], output=usage['output_tokens'],
                uncached_input=usage['input_tokens'] - cached if cached is not None else None,
                cache_read_input=cached,
                cache_write_input=usage.get('cache_write_input_tokens'),
                reasoning_output=usage.get('reasoning_output_tokens'))


def replay_all(root=ROOT):
    root = Path(root)
    for path, digest in PINS.items():
        if hashlib.sha256((root / path).read_bytes()).hexdigest() != digest:
            raise ValueError(f"invalid input identity: {path}")
    # The imported scorers execute from this checkout even for a copied root.
    for module, path in ((replay, 'replay.py'), (report, 'report.py')):
        if hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest() != PINS[path]:
            raise ValueError(f"invalid loaded scorer identity: {path}")
    return build_report(root, json.loads((root / "runs/native-pilot.json").read_bytes()), PINS)


def build_report(root, native, pins):
    """Apply the historical rubric after the caller has verified its input identities."""
    questions_list = json.loads((root / "questions.json").read_text())
    questions = {q['id']: q for q in questions_list}
    corpus = root / 'corpora'
    targeted = json.loads((root / 'runs/targeted-read.json').read_text())
    targeted_scores = replay.score(targeted, corpus)
    # The historical scorer uses its own pinned labels; verify those too when
    # testing a copied input root.
    if root != ROOT and (ROOT / 'questions.json').read_bytes() != (root / 'questions.json').read_bytes():
        raise ValueError('invalid input identity: questions.json')
    expected = {(client, q, trial) for client in ('codex', 'copilot')
                for q in questions for trial in (1, 2, 3)}
    if not isinstance(native, list) or len(native) != len(expected) or {
        (r['client'], r['id'], r['trial']) for r in native
    } != expected:
        raise ValueError('invalid native attempt identities')
    records = []
    for row, score in zip(targeted, targeted_scores):
        records.append(dict(schema_version=1, suite='targeted-read', client='targeted-read',
                            question=row['id'], trial=1, verdict=score['status'], reason=None,
                            scorer_revision=SCORER_REVISION, timing_boundary='unavailable',
                            elapsed_seconds=None, native_usage=None, normalized_tokens=None, portable_transcript_tokens=None,
                            monetary_cost=None, version=None, model=None, source_revision=row['revision']))
    for row in native:
        reason = None
        if row['process_status'] != 0 or 'response' not in row:
            reason = f"process status: {row['process_status']} or missing response"
        else:
            answer = dict(row['response'], id=row['id'], revision=row['revision'], status='answered')
            try:
                replay.check_question(questions[row['id']], answer, corpus)
            except ValueError as error:
                reason = str(error)
        records.append(dict(schema_version=1, suite='native-pilot', client=row['client'],
                            question=row['id'], trial=row['trial'], verdict='failed' if reason else 'passed',
                            reason=reason, scorer_revision=SCORER_REVISION,
                            timing_boundary='model-command-only', elapsed_seconds=row['elapsed_seconds'],
                            native_usage=row['native_usage'], portable_transcript_tokens=row['portable_transcript_tokens'],
                            normalized_tokens=normalized_usage(row), monetary_cost=None, version=row['version'],
                            model=row['model'], source_revision=row['revision']))
    # Compare against the original aggregate scorer, independently of saved status.
    # The original scorer requires numeric durations only to calculate a median.
    # Substitute a disposable value for that unused statistic, never for the report.
    scorer_rows = [dict(row, elapsed_seconds=0 if row['elapsed_seconds'] is None else row['elapsed_seconds'])
                   for row in native]
    originals = report.summarize(scorer_rows, questions, corpus)
    grouped = defaultdict(list)
    for record in records:
        key = (record['suite'], record['client'], record['question'], record['timing_boundary'],
               record['version'], tuple(record['model'] or ()))
        grouped[key].append(record)
    groups = []
    for (suite, client, question, boundary, version, models), rows in sorted(grouped.items()):
        successes = sum(r['verdict'] == 'passed' for r in rows)
        groups.append(dict(schema_version=1, suite=suite, client=client, question=question,
                           timing_boundary=boundary, version=version, model=list(models) or None, attempts=len(rows), grounded_successes=successes,
                           elapsed_seconds=[r['elapsed_seconds'] for r in rows],
                           failure_reasons=[r['reason'] for r in rows if r['reason']],
                           seconds_per_grounded_success=rate([r['elapsed_seconds'] for r in rows], successes),
                           tokens_per_grounded_success=rate(
                               [r['normalized_tokens']['total'] if r['normalized_tokens'] else None for r in rows],
                               successes),
                           monetary_cost_per_grounded_success=None))
        if suite == 'native-pilot':
            original = next(o for o in originals if o['client'] == client and o['question'] == question)
            if (original['trials'], original['grounded_answers']) != (len(rows), successes):
                raise ValueError(f'{client}/{question}: historical scorer disagreement')
    for record in records:
        record['source_sha256'] = questions[record['question']]['sha256']
        record['artifact'] = ('runs/native-pilot.json' if record['suite'] == 'native-pilot'
                              else 'runs/targeted-read.json')
    return dict(schema_version=1, scorer_revision=SCORER_REVISION, pins=pins,
                provenance={'historical_environment': None, 'replay_environment': dict(os=platform.system(), architecture=platform.machine(),
                                                       python=platform.python_version()),
                            'codex_usage_revision': '092d3acd6bec3e3a14bdc7e7a2810ab628ab759d',
                            'copilot_usage': 'raw counters; historical bucket semantics unverified',
                            'portable_counts': 'not captured', 'monetary_cost': 'not verified'},
                attempts=records, groups=groups)


def main():
    try:
        print(json.dumps(replay_all(), indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f'failed: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
