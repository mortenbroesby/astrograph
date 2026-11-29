#!/usr/bin/env python3
"""Replay the two source-pinned studies without network or private inputs."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import statistics
import sys

ROOT = Path(__file__).resolve().parents[2]
PINS = Path(__file__).with_name('pins.json')
STUDIES = (
    dict(id='274', commit='d9a4ff784e9f7f1e10444258d9eebcfbd99a74b5',
         replay='benchmarks/zustand-heldout/matched/matched_replay.py',
         question='Native versus prompted Astrograph-assisted source retrieval',
         treatment='Native local reads versus a prompt to consult Astrograph; local reads remain allowed.',
         decision='Descriptive only; directed costs more in aggregate. No stable timing advantage.',
         next_action='Test the observed missing limit description in a controlled comparison, as executed in study 284.',
         reversal='Replicate on another independently labelled task before inferring a general benefit.',
         evidence_url='https://github.com/mortenbroesby/astrograph/pull/274',
         limitations='One previously public question; four pairs; host load 47.1–173.4 with concurrent engineering gates. No generalization, causality, unprompted adoption, post-edit or cross-worktree claim.'),
    dict(id='284', commit='a158ecbdd4f72ad503a793a37efa1dd97a93896d',
         replay='benchmarks/zustand-heldout/limit-description/experiment_replay.py',
         question='Does displaying the search limit change cost per grounded answer?',
         treatment='Both arms use the same directed prompt and adapter; candidate adds range 1–10 and default 5 to the search limit description.',
         decision='Accept for independent replication; control remains the default.',
         next_action='Replicate independently on a distinct labelled question, retaining the original default.',
         reversal='A lost grounded pass or worse primary cost rejects the candidate. Missing exposure or required cost makes the experiment inconclusive.',
         evidence_url='https://github.com/mortenbroesby/astrograph/pull/284',
         limitations='One previously public question; four pairs; host load 15.8–22.4, potential provider cache sharing and nondeterministic workflows. Pair 1 reversed both aggregate improvements; no stable latency or general product claim.'),
)


def validate_result(study, result):
    names = ('native', 'directed') if study['id'] == '274' else ('control', 'candidate')
    if set(result['arms']) != set(names) or len(result['attempts']) != 8:
        raise ValueError('incompatible replay schema')
    expected_order = [names[0], names[1], names[1], names[0]] * 2
    if [(r['slot'], r['pair'], r['arm']) for r in result['attempts']] != [
            (i, (i+1)//2, arm) for i, arm in enumerate(expected_order, 1)]:
        raise ValueError('incompatible frozen roster')
    for name in names:
        arm = result['arms'][name]
        rows = [row for row in result['attempts'] if row['arm'] == name]
        launched = grounded = 0
        for row in rows:
            quality = row['quality']
            if type(row['launched']) is not bool or type(quality['grounded']) is not bool:
                raise ValueError('incompatible quality outcome')
            if quality['grounded'] and (not row['launched'] or not quality['strict_format'] or
                    quality['contradiction'] or set(quality['facts']) != {'cache','invoke','equal','different'} or
                    not all(f['correct'] is True and f['source_complete'] is True for f in quality['facts'].values())):
                raise ValueError('unsupported grounded quality')
            launched += row['launched']
            grounded += quality['grounded']
        if (arm['scheduled'], arm['launched'], arm['grounded'], arm['failed']) != (
                len(rows), launched, grounded, launched - grounded):
            raise ValueError('incompatible quality denominator')
        arm['unobserved'] = len(rows) - launched
        for unit in ('tokens', 'seconds'):
            metric = arm[unit]
            components = [r[unit] for r in rows]
            for value in components:
                if value is not None and (type(value) not in (int, float) or not math.isfinite(value) or value < 0):
                    raise ValueError('incompatible cost component')
            total = None if None in components else sum(components)
            rate = None if total is None or not grounded else total / grounded
            if metric['components'] != components or metric['total'] != total or metric['per_grounded'] != rate:
                raise ValueError('incompatible cost numerator or rate')
            reason = 'incomplete numerator' if total is None else ('zero grounded successes' if not grounded else None)
            if metric['reason'] != reason:
                raise ValueError('incompatible rate semantics')
            metric['denominator'] = grounded
    if study['id'] == '274':
        controls = result['negative_controls']
        if (controls['wrong_source']['grounded'] is not False or
                controls['wrong_source']['costs_preserved'] is not True or
                controls['omitted_slot']['rejected'] is not True):
            raise ValueError('negative control incorrectly accepted')
    if study['id'] == '284':
        controls = result['negative_controls']
        if (controls['wrong_source']['grounded'] is not False or
            controls['wrong_source']['costs_preserved'] is not True or
            controls['missing_treatment']['decision'] != 'inconclusive'):
            raise ValueError('negative control incorrectly accepted')
        if result['decision'] != 'accept-for-replication' or result['uncertainties'] or result['lost_control_passes']:
            raise ValueError('unsupported frozen decision')
        if any(not row['quality']['grounded'] or not row['delivered'] for row in result['attempts']):
            raise ValueError('unsupported frozen quality decision')
        for unit in ('tokens', 'seconds'):
            control = result['arms']['control'][unit]['per_grounded']
            candidate = result['arms']['candidate'][unit]['per_grounded']
            if control is None or candidate is None:
                raise ValueError('unsupported frozen cost decision')
            if result['primary_deltas'][unit] != candidate - control:
                raise ValueError('inconsistent primary delta')
            if candidate >= control:
                raise ValueError('unsupported frozen cost decision')
    return result


def build(root=ROOT, pins_path=PINS):
    pins = json.loads(pins_path.read_text(encoding='utf-8'))
    studies = []
    for definition in STUDIES:
        study = dict(definition)
        study['source_reproduction_command'] = 'python3 -B ' + study['replay']
        try:
            for path, expected in pins[study['id']].items():
                if hashlib.sha256((root / path).read_bytes()).hexdigest() != expected:
                    raise ValueError('changed pinned evidence: ' + path)
            completed = subprocess.run([sys.executable, '-B', str(root / study['replay'])], cwd=root,
                                       capture_output=True, text=True, check=True)
            result = json.loads(completed.stdout)
            if study['id'] == '274':
                command = root / 'benchmarks/study_reports/matched_controls.py'
                controls = subprocess.run([sys.executable, '-B', str(command)], cwd=root,
                                          capture_output=True, text=True, check=True)
                result['negative_controls'] = json.loads(controls.stdout)
            result = validate_result(study, result)
            observations = json.loads((root / ('benchmarks/zustand-heldout/' +
                ('matched' if study['id'] == '274' else 'limit-description') + '/observations.json')).read_text())
            for attempt, source in zip(result['attempts'], observations, strict=True):
                if any(attempt[key] != source[key] for key in ('slot', 'pair', 'arm')):
                    raise ValueError('incompatible observations roster')
                attempt['tool_rounds'] = (source.get('portable') or {}).get('model_tool_rounds')
                attempt['host_load'] = source.get('load')
            if study['id'] == '284':
                result['spread'] = {unit: dict(count=len(values), minimum=min(values),
                    median=statistics.median(values), maximum=max(values)) if values else
                    dict(count=0, minimum=None, median=None, maximum=None)
                    for unit in ('tokens', 'seconds')
                    for values in [[pair[unit] for pair in result['joint_pass_deltas'] if pair[unit] is not None]]}
            manifest_path = root / ('benchmarks/zustand-heldout/' +
                ('matched' if study['id'] == '274' else 'limit-description') + '/manifest.json')
            manifest = json.loads(manifest_path.read_text())
            identity = {key: manifest.get(key) for key in ('prompt_sha256', 'presentation_sha256',
                'revision', 'tree', 'release_revision', 'release_sha256', 'model', 'client', 'reasoning')}
            study.update(status='available', result=result, identity=identity, source_sha256=pins[study['id']],
                         monetary_cost={'value': None, 'reason': 'No applicable price was measured.'},
                         source_reproduction_command='python3 -B ' + study['replay'])
        except (OSError, ValueError, KeyError, TypeError, IndexError, subprocess.SubprocessError) as error:
            study.update(status='unavailable', decision=None, limitations='Study inputs could not be verified.',
                         next_action='Restore the pinned inputs and replay this study.',
                         reason=str(error) if isinstance(error, ValueError) else type(error).__name__)
        studies.append(study)
    return dict(version=1, studies=studies,
        shared_context=dict(corpus='Zustand revision 0ea8be27db13019819fc1c0492e5b672dd7b6f4b, tree 675dfd895848533c6a984399f45fb8a43067e204',
          workload='One previously public useShallow source question; four source-supported facts, blind semantic decisions and source citations.',
          model='Codex CLI 0.162.1, gpt-6.1-terra, low effort, 500000 configured context; provider-internal alias unknown.',
          host='Intel macOS 13.7.8',
          measurement='Both rates include all scheduled attempts. Provider tokens include input and output. Monotonic seconds span client launch through exit and exclude export, checks and grading. Money unknown. Cached input is included in input; reasoning is included in output.',
          cache='Fresh source export and local cache per directed session; provider cache sharing may occur.',
          quality='Offline replay verifies citations and retained independent semantic judgments; it does not independently redo semantic grading or private trace audits.'),
        comparison_limit='The two studies answer different questions. Interpret each pair of arms within its own workload and treatment.')


def display(value):
    if value is None:
        return 'unknown'
    if isinstance(value, int):
        return f'{value:,}'
    return f'{value:,.2f}'


def markdown(report):
    lines = ['# Grounded study report', '', report['comparison_limit'], '',
             report['shared_context']['measurement'], '', report['shared_context']['quality']]
    for study in report['studies']:
        lines.extend(['', f"## #{study['id']} · {study['question']}", '',
                      study['treatment'], '', f"Source commit `{study['commit']}`.",
                      f"Reproduce with `{study['source_reproduction_command']}`."])
        if study['status'] != 'available':
            lines.extend(['', f"Unavailable. {study['reason']}", '', study['next_action']])
            continue
        result = study['result']
        lines.extend(['', '| Arm | Scheduled | Grounded | Failed | Unobserved | Total tokens | Tokens/success | Total seconds | Seconds/success |',
                      '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |'])
        for name, arm in result['arms'].items():
            fields=[name,arm['scheduled'],arm['grounded'],arm['failed'],arm['unobserved'],
                    arm['tokens']['total'],arm['tokens']['per_grounded'],arm['seconds']['total'],arm['seconds']['per_grounded']]
            lines.append('| '+' | '.join([name]+[display(x) for x in fields[1:]])+' |')
        lines.extend(['', '| Arm | Cached input | Uncached input | Output | Observed tool rounds |',
                      '| --- | ---: | ---: | ---: | ---: |'])
        for name, arm in result['arms'].items():
            counters = arm['provider_subsets']
            attempts=[a for a in result['attempts'] if a['arm']==name]
            rounds=[a['tool_rounds'] for a in attempts]
            total_rounds=None if None in rounds else sum(rounds)
            lines.append(f"| {name} | {display(counters['cache_read_input'])} | {display(counters['uncached_input'])} | "
                         f"{display(counters['output'])} | {display(total_rounds)} |")
        checks = result['negative_controls']
        safeguard = ('Omitting a scheduled slot is rejected.' if 'omitted_slot' in checks else
                     'Removing observed treatment makes the result inconclusive.')
        lines.extend(['', 'The wrong-source control fails grading and keeps all incurred costs. ' + safeguard,
                      '', f"**Decision.** {study['decision']}", '', study['limitations'], '',
                      f"**Next action.** {study['next_action']}", '', study['reversal'], '', f"[Study and independent review]({study['evidence_url']})", ''])
        spread=result['spread']
        for unit in ('tokens','seconds'):
            item=spread[unit]
            lines.append(f"- Paired {unit} deltas across {item['count']} jointly observed pairs: "
                         f"{display(item['minimum'])} to {display(item['maximum'])}, median {display(item['median'])}.")
        lines.append('')
        lines.append('Per-attempt grades, full pin hashes and numerator components are available in the JSON output.')
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--format', choices=('json', 'markdown'), default='json')
    args = parser.parse_args()
    report = build()
    print(markdown(report), end='') if args.format == 'markdown' else print(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False))
    return 0 if all(s['status'] == 'available' for s in report['studies']) else 1


if __name__ == '__main__':
    sys.exit(main())
