"""Offline preparation and audit for the answer-only diagnostic. No model calls."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = '13485aee313515cae6d83979c314e6f2e349b446'
PRIOR = HERE.parent / 'trace-evidence-handoff'
spec = importlib.util.spec_from_file_location('preserved_source_checks',
    HERE.parent / 'trace-qualification/qualification.py')
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
OLD = prior.read(PRIOR / 'freeze.json')
VARIANTS = ('original', 'edited')
ENVIRONMENT_SHA256 = 'beeb3cee81365f2685f9ee897063920e8440860fe18339eaf247bed8514d7df6'
PROMPT = OLD['question'] + OLD['answer_format']
SETTINGS = dict(model=OLD['settings']['model'], effort='low', context_window=500000,
                deadline_seconds=100, token_limit=None, money_limit=None, attempts_per_cell=1)
# These permutations and intervals come from the independent packet proposal.
# No letters, causal labels, expected facts or arm names enter model context.
ORDER = {'source': list(range(12)), 'causal': [7, 8, 5, 1, 2, 0, 11, 9, 10, 6, 3, 4]}
SPANS = [('index.tsx', 3, 13), ('index.tsx', 80, 84), ('index.tsx', 128, 140),
         ('index.tsx', 152, 153), ('index.tsx', 166, 170), ('index.tsx', 270, 277),
         ('index.tsx', 314, 314), ('index.tsx', 337, 337), ('index.tsx', 352, 354),
         ('@active', 229, 232), ('@active', 248, 249), ('@active', 259, 277)]
ROSTER = [dict(slot=i, variant=v, order=o) for i, (v, o) in enumerate([
    ('original', 'source'), ('original', 'causal'), ('edited', 'causal'), ('edited', 'source')], 1)]


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def write(path, obj):
    with path.open('x') as stream:
        json.dump(obj, stream, indent=2, ensure_ascii=False)
        stream.write('\n')


def blocks(fixture, variant, variant_root=False):
    require(variant in VARIANTS, 'unknown source version')
    root = fixture if variant_root else fixture / variant
    result = []
    for name, start, end in SPANS:
        if name == '@active':
            name = 'rules.ts' if variant == 'original' else 'deadline-rules.ts'
        path = 'demos/merge-bouncer/' + name
        raw = (root / path).read_bytes()
        expected = next(f['blob'] for f in OLD['tasks'][variant] if f['path'] == path)
        require(prior.blob(raw) == expected, 'wrong or stale source blob: ' + path)
        lines = raw.splitlines(keepends=True)
        lo, hi = sum(map(len, lines[:start-1])), sum(map(len, lines[:end]))
        excerpt = raw[lo:hi]
        result.append(dict(path=path, start=start, end=end, byte_start=lo, byte_end=hi,
                           blob=expected, sha256=digest(excerpt), text=excerpt.decode('utf-8')))
    return result


def coverage(items, variant):
    """Coordinates only; semantic packet sufficiency needs independent review."""
    lines = {}
    for block in items:
        lines.setdefault(block['path'], set()).update(range(block['start'], block['end'] + 1))
    return [fact['id'] for fact in OLD['tasks'][variant] if not any(
        all(set(range(a, b+1)) <= lines.get(fact['path'], set()) for a, b in alt)
        for alt in fact['alternatives'])]


def packet(items, order):
    return 'Source excerpts:\n\n' + '\n'.join(
        f"{b['path']}:{b['start']}-{b['end']}\n{b['text']}"
        for b in (items[i] for i in ORDER[order]))


def command(client, workdir, answer, evidence):
    # Controller executes in a fresh empty workdir and fresh CODEX_HOME with
    # the pinned catalogue; no checkout, skills, tools or earlier answers.
    cmd = [str(client), 'exec', '--ignore-user-config', '--ignore-rules', '--ephemeral',
           '--skip-git-repo-check']
    for feature in ('apps', 'plugins', 'memories', 'multi_agent', 'hooks', 'incremental_tools',
                    'code_mode_host', 'code_mode', 'code_mode_only', 'code_mode_tool_search',
                    'tool_suggest', 'remote_plugin', 'multi_agent_v2', 'goals', 'image_generation',
                    'view_image', 'shell_tool', 'unified_exec', 'skill_search', 'sleep_tool',
                    'default_mode_request_user_input'):
        cmd += ['--disable', feature]
    cmd += ['--enable', 'skip_host_skill_discovery']
    for setting in ('project_doc_max_bytes=0', 'web_search="disabled"', 'approval_policy="never"',
                    'tools.experimental_request_user_input.enabled=false', 'tools.update_plan.enabled=false',
                    'default_permissions="trial"', 'permissions.trial.network.enabled=false',
                    'permissions.trial.filesystem={":root"="read","/Users"="deny",'
                    '"/private/tmp"="deny","/private/var/tmp"="deny","/private/var/folders"="deny",'
                    + json.dumps(str(workdir)) + '="read"}',
                    'model_reasoning_effort="low"', 'model_context_window=500000',
                    'model_catalog_json=' + json.dumps(str(Path(answer).parent / 'client-config/models.json')),
                    'cli_auth_credentials_store="file"',
                    'developer_instructions=' + json.dumps(evidence, ensure_ascii=False)):
        cmd += ['-c', setting]
    return cmd + ['-m', SETTINGS['model'], '--json', '-o', str(answer), PROMPT]


def freeze(fixture):
    packets = {}
    for variant in VARIANTS:
        prior.verify_source(fixture / variant, variant, OLD)
        items = blocks(fixture, variant)
        require(not coverage(items, variant), 'packet omits rubric coordinates')
        packets[variant] = dict(blocks=[{k: v for k, v in b.items() if k != 'text'} for b in items],
            orders={o: dict(sha256=digest(packet(items, o).encode()), bytes=len(packet(items, o).encode()))
                    for o in ORDER})
    client = Path(shutil.which('codex')).resolve()
    require(prior.sha(client) == OLD['client_executable_sha256'], 'pinned client changed')
    catalog = ROOT / 'target/replay-review/models.json'
    require(prior.sha(catalog) == OLD['model_catalog_sha256'], 'pinned catalogue changed')
    return dict(version=1, base=BASE, contract=next(c for c in prior.read(ROOT / 'engineering/tasks.json')
        if c['id'] == 'frontend-trace-answer-coverage'), prior_freeze_sha256=prior.sha(PRIOR / 'freeze.json'),
        question=OLD['question'], answer_format=OLD['answer_format'], prompt_sha256=digest(PROMPT.encode()),
        tasks=OLD['tasks'], source_pins=OLD['source_pins'], source_revision=OLD['source_revision'],
        source_tree=OLD['source_tree'], packets=packets, order=ORDER, roster=ROSTER, settings=SETTINGS,
        client_executable_sha256=prior.sha(client), model_catalog_sha256=OLD['model_catalog_sha256'],
        wrapper='Source excerpts:\n\n{path}:{start}-{end}\n{exact source bytes}; blocks separated by newline',
        source_review_sha256=prior.sha(ROOT / 'target/replay-review/packet-review.md'),
        environment_context_sha256=ENVIRONMENT_SHA256,
        review_status='See independently reviewed pre-dispatch freeze receipt.',
        artifact_sha256={str(p.relative_to(ROOT)): prior.sha(p) for p in
            (HERE / 'trial.py', HERE / 'test_trial.py', HERE / 'dispatch.py',
             HERE.parent / 'trace-qualification/qualification.py', PRIOR / 'freeze.json',
             PRIOR / 'results.json', *(ROOT / p for p in OLD['contract']['specs']))})



def environment_digest(text, workdir):
    """Normalize dynamic fields in the installed client's exact envelope."""
    require(re.findall(r'<cwd>(.*?)</cwd>', text) == [str(workdir)],
            'unexpected question environment')
    value = text.rstrip().replace(str(workdir), '<WORKDIR>')
    value = value.replace(str(Path(workdir).parent), '<SLOT>')
    value = re.sub(r'<current_date>[0-9]{4}-[0-9]{2}-[0-9]{2}</current_date>',
                   '<current_date>DATE</current_date>', value)
    value = re.sub(r'/codex-arg0[A-Za-z0-9]+(?=</path>)', '/codex-arg0REDACTED', value)
    prefix, opening, rest = value.partition('<file_system type="restricted">')
    entries, closing, suffix = rest.partition('</file_system>')
    items = re.findall(r'<entry [^>]+>[^<]*(?:<[^>]+>[^<]*)*?</entry>', entries)
    require(opening and closing and items and ''.join(items) == entries,
            'unexpected question environment')
    return digest((prefix + opening + ''.join(sorted(items)) + closing + suffix).encode())


def audit_request(request, fixture, variant, order, workdir=None):
    require(request.get('model') == SETTINGS['model'], 'actual request model differs')
    require(request.get('reasoning', {}).get('effort') == SETTINGS['effort'], 'actual request effort differs')
    require(not request.get('tools'), 'tool offer in answer-only request')
    messages = []
    for item in request.get('input', []):
        require(not item.get('tools'), 'nested tool offer')
        require(item.get('type') == 'message', 'non-message input/tool history')
        text = ''.join(p.get('text', '') for p in item.get('content', []))
        require(all(p.get('type') == 'input_text' for p in item.get('content', [])), 'non-text input')
        messages.append((item.get('role'), text))
    user_items = [text for role, text in messages if role == 'user']
    if workdir is not None:
        require(Path(workdir).is_absolute(), 'absolute slot workdir required')
        require(len(user_items) == 2 and environment_digest(user_items[0], workdir) == ENVIRONMENT_SHA256,
                'unexpected question environment')
        user_items = user_items[1:]
    require(user_items == [PROMPT], 'actual question differs')
    require(not request.get('previous_response_id'), 'answer generation must start fresh')
    evidence = packet(blocks(fixture, variant), order)
    developer = [text for role, text in messages if role == 'developer' and evidence in text]
    require(len(developer) == 1 and developer[0].count(evidence) == 1, 'actual excerpt packet/order differs')
    # Ordinary client system/developer context must also be compared across all
    # four actual requests by the controller. Return a packet-redacted digest.
    redacted = [(role, text.replace(evidence, '<EVIDENCE>')) for role, text in messages]
    redacted.append(('instructions', request.get('instructions') or ''))
    if workdir is not None:
        slot = str(Path(workdir).parent)
        redacted = [(role, re.sub(r'/codex-arg0[A-Za-z0-9]+', '/codex-arg0REDACTED',
                                  text.replace(slot, '<SLOT>'))) for role, text in redacted]
    return dict(packet_sha256=digest(evidence.encode()),
                context_sha256=digest(json.dumps(redacted, ensure_ascii=False).encode()),
                normalized_workdir=None if workdir is None else str(workdir), tools=[])


def audit_trace(trace, fixture, variant, order, workdir=None):
    """Inspect retained provider payloads, never a model's account of its tools.

    Identity hashes are returned for independent transport review. These hashes
    bind local bytes, and do not authenticate the provider or the host clock.
    """
    rows = [json.loads(line)['payload'] for line in trace.read_bytes().splitlines()]
    require(not any(r['type'] in ('tool_call_started', 'tool_call_completed') for r in rows),
            'tool invocation in answer-only session')
    requests, identities = [], []
    for event in rows:
        require('invocation_payload' not in event, 'tool invocation payload')
        if event['type'] != 'inference_started':
            continue
        ref = event['request_payload']
        match = re.fullmatch(r'payloads/([0-9]+)\.json', ref['path'])
        require(match is not None and ref.get('raw_payload_id') == 'raw_payload:' + match[1]
                and ref.get('kind') == {'type': 'inference_request'}, 'invalid request reference')
        path = trace.parent / ref['path']
        require(not trace.parent.is_symlink() and not path.parent.is_symlink() and not path.is_symlink(),
                'payload symlink')
        raw = path.read_bytes()
        identities.append(dict(path=ref['path'], sha256=digest(raw)))
        requests.append(audit_request(json.loads(raw), fixture, variant, order, workdir))
    require(len(requests) == 1, 'one answer-generation request required; reconcile retries before scoring')
    return dict(trace_sha256=prior.sha(trace), payloads=identities, requests=requests)


def grade(raw_answer, review, items, variant):
    """Bind independent blind semantics to exact answer bytes and source spans.

    This verifies a review receipt; it cannot judge prose truth automatically.
    Partial answers are retained with every missing/unsupported fact.
    """
    require(review.get('answer_sha256') == digest(raw_answer), 'answer digest mismatch')
    require(review.get('blind') is True, 'blind semantic review required')
    answer = json.loads(raw_answer)
    claims = answer.get('claims')
    require(isinstance(claims, list) and claims, 'missing claims')
    judgments = review.get('claims', [])
    require(len(judgments) == len(claims), 'review must judge every claim')
    support = []
    for claim, judgment in zip(claims, judgments, strict=True):
        require(isinstance(claim.get('text'), str) and claim['text'].strip(), 'empty claim')
        require(type(judgment.get('supported')) is bool and judgment.get('reason'), 'claim judgment missing')
        ranges = {}
        require(isinstance(claim.get('citations'), list), 'missing citations')
        for citation in claim['citations']:
            path, start, end = (citation[k] for k in ('path', 'start', 'end'))
            require(type(start) is int and type(end) is int and 1 <= start <= end, 'invalid citation')
            offered = set().union(*(set(range(b['start'], b['end']+1)) for b in items if b['path'] == path))
            require(set(range(start, end+1)) <= offered, 'citation outside supplied source')
            ranges.setdefault(path, set()).update(range(start, end+1))
        support.append(ranges)
    facts = review.get('facts', {})
    require(set(facts) == {f['id'] for f in OLD['tasks'][variant]}, 'unchanged rubric facts required')
    missing, chain = [], {}
    for fact in OLD['tasks'][variant]:
        judgment = facts[fact['id']]
        indices = judgment.get('claims', [])
        require(isinstance(indices, list) and all(type(i) is int and 0 <= i < len(claims) for i in indices),
                'invalid supporting claim indices')
        require(type(judgment.get('supported')) is bool and judgment.get('reason'), 'fact judgment missing')
        lines = set().union(*(support[i].get(fact['path'], set()) for i in indices))
        supported = bool(indices) and judgment['supported'] and all(judgments[i]['supported'] for i in indices)
        covered = any(all(set(range(a, b+1)) <= lines for a, b in alt) for alt in fact['alternatives'])
        chain[fact['id']] = dict(claims=indices, supported=supported and covered,
                                reason=judgment['reason'], path=fact['path'], blob=fact['blob'])
        if not (supported and covered):
            missing.append(fact['id'])
    unsupported = [i for i, j in enumerate(judgments) if not j['supported'] or not claims[i]['citations']]
    return dict(answer_sha256=digest(raw_answer), complete=not missing and not unsupported,
                missing=missing, unsupported_claims=unsupported, chain=chain)


def summarize(rows):
    require(len(rows) == 4 and sorted((r['slot'], r['variant'], r['order']) for r in rows) ==
            sorted((r['slot'], r['variant'], r['order']) for r in ROSTER), 'exact four-attempt roster required')
    contexts = set()
    for row in rows:
        require(row['state'] in ('completed', 'failed', 'timeout', 'launch-failed', 'interrupted'),
                'nonterminal attempt')
        if row['state'] == 'completed':
            if row.get('transport_error'):
                require(not row.get('grade'), 'unverified transport cannot supply a grade')
                continue
            require(row.get('transport_review') is True, 'independent transport review required')
            requests = row['audit']['requests']
            require(len(requests) == 1, 'one audited request required')
            frozen = prior.read(HERE / 'freeze.json')
            require(requests[0]['packet_sha256'] == frozen['packets'][row['variant']]['orders'][row['order']]['sha256'],
                    'actual packet does not match assigned cell')
            contexts.add(requests[0]['context_sha256'])
            if row.get('answer_error'):
                require(not row.get('grade'), 'score failure cannot supply a grade')
                continue
            require(row['answer_sha256'] == row['grade']['answer_sha256'], 'answer/grade digest mismatch')
            require({k: (v['path'], v['blob']) for k, v in row['grade']['chain'].items()} ==
                    {f['id']: (f['path'], f['blob']) for f in OLD['tasks'][row['variant']]}, 'grade source version differs')
    require(len(contexts) <= 1, 'ordinary request context differs across attempts')
    passing = {order: sum((r.get('grade') or {}).get('complete', False) is True
                          for r in rows if r['order'] == order and r['state'] == 'completed')
               for order in ORDER}
    missing_transport = any(r['state'] != 'completed' or r.get('transport_error') for r in rows)
    contrast = ('transport failures retained; no complete answer contrast' if missing_transport
                else 'both orders passed both versions with compact evidence' if all(n == 2 for n in passing.values())
                else 'answer gap persisted in both orders' if all(n == 0 for n in passing.values())
                else 'mixed observed contrast; inspect each version and missing causal link')
    return dict(status='four attempts retained', complete=passing, attempts=rows, observed_contrast=contrast,
                measured_savings=False, repeatable_effect=False,
                limits='One attempt per cell; source supplied; no natural-use, product effectiveness, qualification or cost verdict.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['freeze', 'verify', 'prepare', 'audit', 'grade'])
    parser.add_argument('fixture', type=Path)
    parser.add_argument('--private', type=Path)
    parser.add_argument('--trace', type=Path)
    parser.add_argument('--answer', type=Path)
    parser.add_argument('--review', type=Path)
    parser.add_argument('--variant', choices=VARIANTS)
    parser.add_argument('--order', choices=ORDER)
    parser.add_argument('--workdir', type=Path)
    args = parser.parse_args()
    current = freeze(args.fixture)
    if args.action == 'freeze':
        write(HERE / 'freeze.json', current)
    else:
        require(current == prior.read(HERE / 'freeze.json'), 'freeze changed')
    if args.action == 'audit':
        require(args.trace and args.variant and args.order, 'trace, variant and order required')
        print(json.dumps(audit_trace(args.trace, args.fixture, args.variant, args.order, args.workdir)))
        return
    if args.action == 'grade':
        require(args.answer and args.review and args.variant, 'answer, blind review and variant required')
        print(json.dumps(grade(args.answer.read_bytes(), prior.read(args.review),
                               blocks(args.fixture, args.variant), args.variant)))
        return
    if args.action == 'prepare':
        private = args.private
        require(private is not None and private.parent.resolve() == Path('/private/tmp') and not private.exists(),
                'fresh private directory under /private/tmp required')
        private.mkdir(mode=0o700)
        for row in ROSTER:
            slot = private / f"slot-{row['slot']}"
            slot.mkdir(mode=0o700)
            workdir = slot / 'workdir'
            workdir.mkdir(mode=0o700)
            evidence = packet(blocks(args.fixture, row['variant']), row['order'])
            (slot / 'packet.txt').write_bytes(evidence.encode())
            write(slot / 'plan.json', dict(row, freeze_sha256=prior.sha(HERE / 'freeze.json'),
                argv=command(Path(shutil.which('codex')).resolve(), workdir, slot / 'answer', evidence),
                status='unlaunched; controller review and freeze acceptance required'))
    print(json.dumps(dict(status='verified; no model calls', packets={v: current['packets'][v]['orders']
        for v in VARIANTS}, coordinate_coverage='10/10 facts on each version; semantics pending')))


if __name__ == '__main__':
    main()
