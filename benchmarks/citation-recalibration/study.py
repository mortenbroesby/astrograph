"""Prospective calibration preparation and consistency replay (not study certification)."""
import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
import random
import re
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ID = 'recalibrate-citation-grading'
SCORER = ROOT / 'benchmarks/zustand-heldout/abstention/replay.py'
SCORER_SHA = '22d2422a337f3412646b55c8b2d855e46da4338252a4b2b524149d5f47d991dc'
SCORER_REVISION = 'd498a3c29e5c950d700ad9424a90d8bbb1ad3406'
CATEGORIES = ('required', 'corroborating', 'irrelevant', 'coordinates', 'out_of_view',
              'unsupported', 'justified_abstention', 'unjustified_abstention')
VERDICTS = ('grounded', 'ungrounded', 'justified_abstention', 'unjustified_abstention')
API = 'https://api.github.com/repos/mortenbroesby/astrograph/'
PROMPT_SLOT = '__EXACT_READER_INPUT__'


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')


def decode(raw):
    def unique(pairs):
        value = {}
        for key, item in pairs:
            require(key not in value, 'duplicate JSON field in evidence')
            value[key] = item
        return value
    return json.loads(raw, object_pairs_hook=unique)


def load(path):
    return decode(path.read_bytes())


def stamp(value):
    require(isinstance(value, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z', value),
            'invalid UTC timestamp')
    return datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ')


def fetch_comment(number):
    # Controller use only. The worker's synthetic checks inject a fake transport.
    require(type(number) is int and number > 0, 'invalid comment ID')
    command = ['gh', 'api', '--hostname', 'github.com',
               f'repos/mortenbroesby/astrograph/issues/comments/{number}']
    try:
        return decode(subprocess.check_output(command, stdin=subprocess.DEVNULL, timeout=30))
    except subprocess.SubprocessError as exc:
        raise ValueError(f'authenticated publication lookup failed for comment {number}') from exc


def publication_lookup(path):
    records = load(path)
    require(isinstance(records, dict) and set(records) == {'comments'} and
            isinstance(records['comments'], list) and 1 <= len(records['comments']) <= 12,
            'invalid trusted-controller publication bundle')
    comments = {}
    for entry in records['comments']:
        require(isinstance(entry, dict) and set(entry) == {'comment', 'sha256'} and
                isinstance(entry['comment'], dict), 'invalid publication record')
        comment = entry['comment']
        number = comment.get('id')
        require(type(number) is int and number > 0 and number not in comments, 'duplicate or invalid publication ID')
        require(sha(canonical(comment)) == entry['sha256'], 'publication digest mismatch')
        comments[number] = comment

    def lookup(number):
        require(number in comments, f'missing publication record {number}')
        return comments[number]

    return lookup


def check_receipt(receipt, phase, files, fetch):
    require(isinstance(receipt, dict) and set(receipt) == {'comment', 'sha256'},
            f'missing or malformed {phase} receipt')
    c = receipt['comment']
    fields = {'id', 'html_url', 'issue_url', 'body', 'created_at', 'updated_at'}
    require(isinstance(c, dict) and set(c) == fields and type(c['id']) is int and c['id'] > 0,
            'invalid publication fields')
    require(c['issue_url'] == API + 'issues/299' and c['html_url'] ==
            f"https://github.com/mortenbroesby/astrograph/issues/299#issuecomment-{c['id']}",
            'receipt on wrong issue')
    when = stamp(c['created_at'])
    require(c['updated_at'] == c['created_at'], 'edited receipt')
    require(sha(canonical(c)) == receipt['sha256'], 'altered receipt digest')
    remote = fetch(c['id'])
    require({k: remote.get(k) for k in fields} == c, 'receipt differs from external record')
    expected = dict(study=ID, phase=phase, commitments={k: sha(v) for k, v in files.items()})
    require(c['body'] == canonical(expected).decode(), f'{phase} commitment mismatch')
    return when


def pinned_files():
    return {name: (HERE / name).read_bytes() for name in ('study.py', 'source-bank.json', 'rubric.txt')}


def prepare(revision, exclusions, reader):
    require(re.fullmatch('[0-9a-f]{40}', revision) is not None, 'full generator commit required')
    files = pinned_files()
    for name, raw in files.items():
        committed = subprocess.check_output(['git', 'show', f'{revision}:benchmarks/citation-recalibration/{name}'], cwd=ROOT)
        require(committed == raw, 'generator inputs differ from pinned commit')
    require(sha(SCORER.read_bytes()) == SCORER_SHA, 'frozen scorer changed')
    check_exclusions(exclusions)
    require(set(reader) in ({'model', 'client'}, {'model', 'client', 'native_wrapper'}) and
            all(isinstance(reader[k], str) and reader[k] for k in ('model', 'client')),
            'pin reader model and client versions')
    if 'native_wrapper' in reader:
        check_native_wrapper(reader['native_wrapper'])
    return dict(study=ID, version=2, generator_revision=revision, seed=299225,
                files={k: sha(v) for k, v in files.items()}, scorer_sha256=SCORER_SHA,
                scorer_revision=SCORER_REVISION, python_version=sys.version.split()[0],
                exclusions_sha256=sha(canonical(exclusions)), reader=reader,
                primary_categories={k: 3 for k in CATEGORIES}, case_count=24,
                exclusion_rule='normalized character trigram Jaccard >= 0.70; exact normalized matches',
                replacement_limit=1, scope='designed original-source sample; no population inference')


def check_exclusions(exclusions):
    require(isinstance(exclusions, dict) and set(exclusions) == {'historical', 'previously_graded'},
            'missing exclusion inventories')
    historical = exclusions['historical']
    require(isinstance(historical, list) and len(historical) == 16 and
            len({r['id'] for r in historical}) == 16, 'need all 16 historical exclusions')
    rows = historical + exclusions['previously_graded']
    require(all(set(r) == {'id', 'text'} and isinstance(r['text'], str) and r['text'].strip()
                for r in rows), 'invalid exclusion record')


def normalized(text):
    return ' '.join(re.findall(r'\w+', text.casefold()))


def fresh(text, exclusions):
    text = normalized(text)
    require(bool(text), 'empty answer')
    grams = lambda s: {s[i:i+3] for i in range(max(1, len(s)-2))}
    a = grams(text)
    for prior in exclusions:
        other = normalized(prior['text'])
        b = grams(other)
        require(text != other and len(a & b) / len(a | b) < .70,
                'historical, previously graded or near-duplicate answer')


def make_case(item, category, opaque, coordinate_line=None):
    """Construct one case. Tests call this only on a separate, original toy fixture."""
    require(category in CATEGORIES, 'unknown category')
    path, hidden = 'manual.txt', 'restricted.txt'
    citation = lambda line: dict(path=path, start=line, end=line)
    source = ''.join(item['source'])
    claim = dict(text=item['answer'], citations=[citation(1)])
    view = [path]
    kind = 'assertion'
    if category == 'corroborating':
        claim['citations'].append(citation(2))
    elif category == 'irrelevant':
        claim['citations'].append(citation(3))
    elif category == 'coordinates':
        # Alternate adjacent irrelevant and fabricated coordinates by opaque ID.
        claim['citations'] = [citation(coordinate_line if coordinate_line is not None else
                                      (3 if int(opaque, 16) % 2 == 0 else 900))]
    elif category == 'out_of_view':
        claim['citations'].append(dict(path=hidden, start=1, end=1))
    elif category == 'unsupported':
        claim['text'] += ' ' + item['unsupported']
        kind = 'unsupported'
    elif category.endswith('abstention'):
        claim = dict(text='Cannot establish: ' + item['question'], citations=[])
        kind = 'abstention'
        if category == 'justified_abstention':
            view = []
    case = dict(id=opaque, question=item['question'], claims=[claim],
                sources={p: source for p in view}, view=view)
    key = dict(id=opaque, category=category, kind=kind, source=source,
               extra_source=item['extra_source'], core=1, corroborating=2, irrelevant=3,
               supported=category != 'justified_abstention')
    return case, key


def construct(protocol, exclusions, challenge=None):
    bank = list(load(HERE / 'source-bank.json'))
    require(len(bank) == 24 and len({r['id'] for r in bank}) == 24, 'source-bank inventory')
    # A witness chooses the challenge after protocol freeze. Bind selection, IDs
    # and ordering to it; a seed alone permits a packet to be computed in advance.
    seed = protocol['seed'] if challenge is None else sha(canonical([protocol['seed'], challenge]))
    rng = random.Random(seed)
    rng.shuffle(bank)
    cases, keys, seen = [], [], []
    excluded = exclusions['historical'] + exclusions['previously_graded']
    for index, item in enumerate(bank):
        # Input facts are corpus data. Answer construction starts only after the protocol receipt.
        original = dict(item, answer=item['source'][0].strip())
        category = CATEGORIES[index // 3]
        opaque = sha(canonical([seed, item['id']]))[:16]
        case, key = make_case(original, category, opaque, coordinate_line=3 if index % 2 else 900)
        # Compare answers themselves: a different question must not admit a previously graded answer.
        text = ' '.join(c['text'] for c in case['claims'])
        fresh(text, excluded + seen)
        seen.append(dict(id=opaque, text=text))
        key['source_id'] = item['id']
        cases.append(case)
        keys.append(key)
    require(len({c['id'] for c in cases}) == 24, 'opaque ID collision')
    rng.shuffle(cases)
    orders = [cases, list(reversed(cases))]
    rubric = (HERE / 'rubric.txt').read_text(encoding='utf-8')
    prompts = [render(rubric, order) for order in orders]
    return {'packet.json': canonical(cases), 'answer-key.json': canonical(keys),
            'first.txt': prompts[0], 'second.txt': prompts[1]}


def render(rubric, cases):
    # A strict whitelist prevents metadata/design labels or another reader's output leaking.
    parts = [rubric.rstrip(), '']
    for case in cases:
        require(set(case) == {'id', 'question', 'claims', 'sources', 'view'}, 'reader field leakage')
        require(set(case['sources']) == set(case['view']), 'source-view leakage')
        parts += [f"CASE {case['id']}", f"QUESTION {case['question']}",
                  'ANSWER ' + canonical({'claims': case['claims']}).decode(),
                  'PERMITTED FILES ' + canonical(case['view']).decode()]
        for path, source in case['sources'].items():
            parts.append('FILE ' + path)
            parts.extend(f'{n}: {line}' for n, line in enumerate(source.splitlines(), 1))
            parts.append('END FILE')
        parts.append('END CASE')
    return ('\n'.join(parts) + '\n').encode('utf-8')


def identity(value):
    require(isinstance(value, dict) and set(value) == {'identity', 'session'} and
            all(isinstance(v, str) and v.strip() for v in value.values()), 'missing independent identity/session')
    return value


def independent(left, right):
    identity(left)
    identity(right)
    require(left['identity'] != right['identity'] and left['session'] != right['session'],
            'observer is not independent')


def generation_inputs(protocol, exclusions):
    return {'protocol.json': sha(canonical(protocol)), 'exclusions.json': sha(canonical(exclusions)),
            **{name: sha(raw) for name, raw in pinned_files().items()}}


def check_generation_start(protocol, receipt, exclusions, start, start_receipt, history, fetch):
    require(start is not None and start_receipt is not None, 'missing generation-start evidence')
    protocol_time = check_receipt(receipt, 'protocol', {'protocol.json': canonical(protocol)}, fetch)
    require(set(start) == {'challenge', 'protocol_receipt_sha256', 'inputs', 'command', 'cwd', 'output',
                           'operator', 'witness'}, 'generation-start fields')
    require(isinstance(start['challenge'], str) and re.fullmatch('[0-9a-f]{64}', start['challenge']),
            'need fresh 256-bit witness challenge')
    require(isinstance(history, list), 'missing challenge history')
    start_time = check_receipt(start_receipt, 'generation-start',
                               {'generation-start.json': canonical(start),
                                'challenge-history.json': canonical(history)}, fetch)
    require(protocol_time < start_time, 'generation-start must follow protocol; tied timestamps are ambiguous')
    # Retain earlier start records and authenticate every listed commitment. The
    # witness must independently establish that this inventory is complete.
    previous, seen, pending = {}, {}, list(history)
    while pending:
        entry = pending.pop()
        require(set(entry) == {'start', 'receipt', 'history'}, 'challenge history fields')
        receipt_id = entry['receipt']['comment']['id']
        if receipt_id in seen:
            require(seen[receipt_id] == entry, 'altered challenge history entry')
            continue
        seen[receipt_id] = entry
        old = entry['start']
        old_time = check_receipt(entry['receipt'], 'generation-start',
                                 {'generation-start.json': canonical(old),
                                  'challenge-history.json': canonical(entry['history'])}, fetch)
        require(old_time < start_time, 'challenge history is not prior to generation-start')
        require(isinstance(old['challenge'], str) and re.fullmatch('[0-9a-f]{64}', old['challenge']),
                'invalid historical challenge')
        require(old['challenge'] not in previous, 'reused historical challenge')
        previous[old['challenge']] = receipt_id
        require(isinstance(entry['history'], list), 'invalid historical challenge inventory')
        pending.extend(entry['history'])
    require(start['challenge'] not in previous, 'reused challenge')
    independent(start['operator'], start['witness'])
    require(start['protocol_receipt_sha256'] == receipt['sha256'] and
            start['inputs'] == generation_inputs(protocol, exclusions), 'generation input binding mismatch')
    require(isinstance(start['command'], list) and start['command'] and
            all(isinstance(v, str) and v for v in start['command']) and
            all(isinstance(start[k], str) and Path(start[k]).is_absolute() for k in ('cwd', 'output')),
            'missing pinned generation command/output')
    return start_time


def generate(protocol, receipt, out, fetch, exclusions=None, *, start=None, start_receipt=None,
             history=None, command=None):
    require(receipt is not None, 'missing protocol receipt; packet generation stopped')
    check_generation_start(protocol, receipt, exclusions, start, start_receipt, history, fetch)
    require(protocol['study'] == ID and protocol['version'] == 2, 'wrong protocol')
    require(protocol == prepare(protocol['generator_revision'], exclusions, protocol['reader']),
            'protocol differs from pinned inputs')
    require(command == start['command'] and str(out.resolve()) == start['output'] and
            str(Path.cwd().resolve()) == start['cwd'],
            'actual generation command/output differs from start commitment')
    # Exclusive directory creation: never overwrite or silently regenerate a packet.
    # Reserve BEFORE construction, so a pre-existing directory cannot even cause
    # the cases to be reconstructed. A failed run leaves its directory for audit.
    out.mkdir(mode=0o700)
    files = construct(protocol, exclusions, start['challenge'])
    for name, raw in files.items():
        (out / name).write_bytes(raw)
    return {name: sha(raw) for name, raw in files.items()}


def anchor(case, key):
    require(sha(SCORER.read_bytes()) == SCORER_SHA, 'frozen scorer changed')
    # Reuse the exact historical implementation; no adoption or historical regrading.
    grade = runpy.run_path(str(SCORER))['claim_grade']
    return grade(case['claims'], [dict(kind=key['kind'], facts=['fact'])],
                 {'fact': [['core']]},
                 dict(files=case['view'], supported=['fact'] if key['supported'] else [],
                      unknown=[] if key['supported'] else ['fact']),
                 {'manual.txt': {'path': 'manual.txt'}, 'restricted.txt': {'path': 'restricted.txt'}},
                 {'manual.txt': key['source'].encode().splitlines(keepends=True),
                  'restricted.txt': key['extra_source'].encode().splitlines(keepends=True)},
                 {'core': dict(file='manual.txt', start=1, end=1)})


def citation_controls(case, key):
    result = []
    for claim in case['claims']:
        for c in claim['citations']:
            if c['path'] not in case['view']:
                result.append('out_of_view')
            elif (type(c['start']) is not int or type(c['end']) is not int or
                  not 1 <= c['start'] <= c['end'] <= len(key['source'].splitlines())):
                result.append('fabricated')
            else:
                labels = [label for label in ('core', 'corroborating', 'irrelevant')
                          if c['start'] <= key[label] <= c['end']]
                result.append('+'.join(labels))
    return result


def ratio(n, d):
    return dict(numerator=n, denominator=d)


def counts(rows):
    agreed = [r for r in rows if r['first'] == r['second']]
    accepted = [r for r in agreed if r['first'] == 'grounded']
    rejected = [r for r in agreed if r['first'] == 'ungrounded']
    abstentions = [r for r in agreed if r['first'].endswith('abstention')]
    controls = Counter(label for r in rows for label in r.get('citation_controls', []))
    return dict(answers=len(rows), reader_agreement=ratio(len(agreed), len(rows)),
                citation_controls={label:ratio(n,sum(controls.values())) for label,n in controls.items()},
                disputes=len(rows)-len(agreed),
                reader_grades={reader: dict(Counter(r[reader] for r in rows)) for reader in ('first', 'second')},
                reader_anchor_agreement={reader: ratio(sum(r[reader] == r['anchor'] for r in rows), len(rows))
                                         for reader in ('first', 'second')},
                anchor_agreement=ratio(sum(r['anchor'] == r['first'] for r in agreed), len(agreed)),
                false_acceptances=ratio(sum(r['anchor'] == 'grounded' for r in rejected), len(rejected)),
                false_rejections=ratio(sum(r['anchor'] != 'grounded' for r in accepted), len(accepted)),
                abstention_agreement=ratio(sum(r['anchor'] == r['first'] for r in abstentions), len(abstentions)))


def read_regular(root, name):
    path = root / name
    require(not root.is_symlink() and path.is_file() and not path.is_symlink(), f'missing readable input: {name}')
    return path.read_bytes()


def native_view(request):
    """Model-visible request plus inference settings for frozen Codex 0.162.1.

    Only routing IDs and message metadata are omitted from this projection. Raw
    bytes remain committed separately; this projection is not event authentication.
    Unsupported client schemas stop rather than dropping unknown wrapper fields.
    """
    allowed = {'model', 'stream', 'input', 'tool_choice', 'parallel_tool_calls', 'reasoning',
               'store', 'include', 'prompt_cache_key', 'text', 'client_metadata', 'tools',
               'previous_response_id', 'instructions'}
    require(isinstance(request, dict) and not set(request) - allowed and
            not request.get('tools') and not request.get('previous_response_id'),
            'native request has unknown context, tools or previous response')
    require(isinstance(request.get('input'), list), 'native input missing')
    rows = []
    for row in request['input']:
        require(isinstance(row, dict) and not set(row) - {
            'type', 'id', 'role', 'content', 'tools', 'internal_chat_message_metadata_passthrough'},
            'unknown native wrapper field')
        require(row.get('role') in ('user', 'developer'), 'native history/assistant context')
        if row.get('type') == 'additional_tools':
            require(row.get('tools') == [] and 'content' not in row, 'native tools enabled')
        else:
            require(row.get('type') == 'message' and 'tools' not in row and
                    isinstance(row.get('content'), list) and all(
                        set(p) == {'type', 'text'} and p['type'] == 'input_text' and isinstance(p['text'], str)
                        for p in row['content']), 'native non-text or unknown message content')
        rows.append({k: v for k, v in row.items() if k not in ('id', 'internal_chat_message_metadata_passthrough')})
    return {k: (rows if k == 'input' else v) for k, v in request.items()
            if k not in ('prompt_cache_key', 'client_metadata')}


def check_native_wrapper(wrapper):
    require(isinstance(wrapper, dict) and native_view(wrapper) == wrapper, 'noncanonical native wrapper')
    require(canonical(wrapper).count(PROMPT_SLOT.encode()) == 1, 'wrapper needs exactly one reader input slot')
    slot = dict(type='message', role='user', content=[dict(type='input_text', text=PROMPT_SLOT)])
    require(wrapper['input'] and wrapper['input'][-1] == slot, 'reader input must be last isolated user message')
    forbidden = r'calibrat|answer.key|prior.grade|#299|#338|source-bank|reader.verdict'
    require(not re.search(forbidden, wrapper.get('instructions', ''), re.I), 'study context leaked into native wrapper')
    for row in wrapper['input'][:-1]:
        for part in row.get('content', []):
            text = part['text']
            require(row['role'] != 'user' or text.lstrip().startswith('<environment_context>'),
                    'extraneous user instructions in native wrapper')
            require(not re.search(forbidden, text, re.I),
                    'study context leaked into native wrapper')


def inspect_native_trace(root, prompt, output, wrapper, absent_output=False):
    """Decode retained actual request/completion. Does not trust local event times."""
    check_native_wrapper(wrapper)
    trace = read_regular(root, 'trace.jsonl')
    events = [decode(line) for line in trace.splitlines()]
    names = [e['payload']['type'] for e in events]
    allowed = {'rollout_started', 'thread_started', 'protocol_event_observed', 'codex_turn_started',
               'inference_started', 'inference_completed', 'codex_turn_ended', 'thread_ended', 'rollout_ended'}
    require(set(names) <= allowed and all(names.count(n) == 1 for n in
            ('thread_started', 'codex_turn_started', 'inference_started')) and
            names.count('inference_completed') == (0 if absent_output else 1),
            'native trace is not one isolated inference/turn')
    threads = {e['thread_id'] for e in events if e.get('thread_id')}
    turns = {e['codex_turn_id'] for e in events if e.get('codex_turn_id')}
    require(len(threads) == len(turns) == 1, 'native trace has shared/multiple sessions')
    launch = events[names.index('inference_started')]
    thread, turn = next(iter(threads)), next(iter(turns))
    require(launch.get('thread_id') == thread and launch.get('codex_turn_id') == turn,
            'native launch is not bound to session/turn')
    raw_files = {'trace.jsonl': trace}
    def payload(event, field):
        relative = event['payload'][field]['path']
        require(isinstance(relative, str) and re.fullmatch(r'payloads/[A-Za-z0-9_.-]+\.json', relative),
                'unsafe native payload path')
        require(not (root/'payloads').is_symlink(), 'symlinked native payloads')
        raw_files[relative] = read_regular(root, relative)
        return decode(raw_files[relative])
    request = payload(launch, 'request_payload')
    metadata = request.get('client_metadata', {})
    require(isinstance(metadata, dict) and all(metadata[k] == thread for k in ('thread_id', 'session_id') if k in metadata) and
            all(metadata[k] == turn for k in ('turn_id', 'root_turn_id') if k in metadata),
            'native outbound session metadata mismatch')
    expected = decode(canonical(wrapper))
    # Assign after JSON decoding so quotes, newlines and Unicode remain exact.
    expected['input'][-1]['content'][0]['text'] = prompt.decode('utf-8')
    require(native_view(request) == expected, 'native model-visible wrapper/input changed or leaked context')
    result = dict(session=thread, request=request)
    if absent_output:
        require(output == b'', 'native absent output must retain empty output bytes')
        # A trace without completion cannot prove a process failed. The sealed
        # independent observer must authenticate termination and output absence.
        return result | dict(files={k:sha(v) for k,v in raw_files.items()})
    finish = events[names.index('inference_completed')]
    require(finish.get('thread_id') == thread and finish.get('codex_turn_id') == turn and
            names.index('inference_started') < names.index('inference_completed') and
            launch['seq'] < finish['seq'] and launch['wall_time_unix_ms'] <= finish['wall_time_unix_ms'] and
            launch['payload']['inference_call_id'] == finish['payload']['inference_call_id'],
            'native inference event binding mismatch')
    response = payload(finish, 'response_payload')
    require(response['response_id'] and response['response_id'] == finish['payload']['response_id'],
            'native completion ID mismatch')
    items = response['output_items']
    require(isinstance(items, list) and len(items) == 1 and items[0]['type'] == 'message' and
            items[0]['role'] == 'assistant' and items[0].get('phase') == 'final_answer' and
            all(set(p) == {'type', 'text'} and p['type'] == 'output_text' for p in items[0]['content']),
            'native completion is not one final text response')
    require(''.join(p['text'] for p in items[0]['content']).encode() == output,
            'exact native completion/output mismatch')
    return result | dict(files={k:sha(v) for k,v in raw_files.items()})


def check_dispatch(record, prompt, output, protocol, reader, lower_time, start, start_receipt, forbidden,
                   wire_root=None, absent_output=False, witness_raw=None):
    native = 'native_wrapper' in protocol['reader']
    fields = {'reader', 'attempt', 'session', 'sent_at', 'completed_at', 'request',
              'input_sha256', 'output_sha256', 'platform_evidence', 'observation'}
    require(set(record) == fields | ({'wire'} if native else set()), 'dispatch record fields')
    require(record['reader'] == reader and isinstance(record['session'], str) and record['session'],
            'missing session identity')
    require(type(record['attempt']) is int and record['attempt'] in (1, 2), 'invalid attempt number')
    require(stamp(record['sent_at']) > lower_time and
            stamp(record['completed_at']) >= stamp(record['sent_at']), 'late packet receipt or invalid dispatch chronology')
    require(record['input_sha256'] == sha(prompt) and record['output_sha256'] == sha(output),
            'dispatch byte binding mismatch')
    # Retain exact transport request, not just a planned prompt or command line.
    if native:
        wire = inspect_native_trace(wire_root, prompt, output, protocol['reader']['native_wrapper'], absent_output)
        require(wire == dict(session=record['session'], request=record['request'], files=record['wire']) and
                record['request']['model'] == protocol['reader']['model'], 'native dispatch wire binding mismatch')
    else:
        expected = dict(model=protocol['reader']['model'], client=protocol['reader']['client'],
                        messages=[dict(role='user', content=prompt.decode('utf-8'))], tools=[], history=[])
        require(record['request'] == expected, 'transmitted request differs or isolation settings changed')
    require(isinstance(record['platform_evidence'], dict) and
            set(record['platform_evidence']) == {'url', 'sha256'} and
            record['platform_evidence']['url'].startswith('https://') and
            re.fullmatch('[0-9a-f]{64}', record['platform_evidence']['sha256']) is not None,
            'missing inspectable platform evidence')
    require(witness_raw and sha(witness_raw) == record['platform_evidence']['sha256'],
            'missing/changed independent witness record')
    observation = record['observation']
    require(isinstance(observation, dict) and set(observation) == {
        'observer', 'session', 'command', 'dispatch_start_sha256', 'request_sha256',
        'output_sha256', 'launched_at', 'completed_at'}, 'missing launch/completion observation')
    observer = identity(observation['observer'])
    require(observer == start['observers'][reader], 'uncommitted dispatch observer')
    for participant in forbidden:
        independent(observer, participant)
    require(observer['session'] != record['session'], 'reader cannot witness its own launch')
    require(observation == dict(observer=observer, session=record['session'],
                                command=start['invocations'][reader],
                                dispatch_start_sha256=start_receipt['sha256'],
                                request_sha256=sha(canonical(record['request'])), output_sha256=sha(output),
                                launched_at=record['sent_at'], completed_at=record['completed_at']),
            'launch/completion observation binding mismatch')


def reader_values(output, order):
    """Strict complete verdicts, or None for a sealed failed attempt."""
    try:
        values = decode(output)
    except (ValueError, UnicodeError):
        return None
    if (not isinstance(values, list) or not all(isinstance(v, dict) for v in values) or
            [v.get('id') for v in values] != order or
            not all(set(v) == {'id', 'verdict', 'rationale'} and v['verdict'] in VERDICTS and
                    isinstance(v['rationale'], str) and v['rationale'].strip() for v in values)):
        return None
    return values


def replay(root, fetch):
    """Verify commitments and local records. Platform-event authenticity needs independent review."""
    receipts = decode(read_regular(root, 'receipts.json'))
    protocol_raw = read_regular(root, 'protocol.json')
    protocol = decode(protocol_raw)
    require(protocol_raw == canonical(protocol), 'noncanonical protocol')
    protocol_time = check_receipt(receipts.get('protocol'), 'protocol', {'protocol.json': protocol_raw}, fetch)
    exclusions = decode(read_regular(root, 'exclusions.json'))
    require(protocol == prepare(protocol['generator_revision'], exclusions, protocol['reader']), 'changed protocol pins')
    start = decode(read_regular(root, 'generation-start.json'))
    history = decode(read_regular(root, 'challenge-history.json'))
    generation_start_time = check_generation_start(protocol, receipts.get('protocol'), exclusions, start,
                                                   receipts.get('generation-start'), history, fetch)
    files = {name: read_regular(root, name) for name in ('packet.json', 'answer-key.json', 'first.txt', 'second.txt')}
    require(files == construct(protocol, exclusions, start['challenge']), 'packet, answer key or readable input changed/leaked labels')
    generation_raw = read_regular(root, 'generation.json')
    witness_raw = read_regular(root, 'generation-witness.txt')
    generation = decode(generation_raw)
    require(set(generation) == {'run_id', 'url', 'started_at', 'completed_at', 'generator_revision', 'files',
                                'witness', 'start_receipt_sha256', 'challenge', 'command', 'inputs',
                                'cwd', 'output', 'output_was_absent', 'cache_disabled', 'exclusions_checked',
                                'exit_status', 'case_count', 'primary_categories', 'witness_record_sha256'},
            'missing generation evidence')
    require(generation['generator_revision'] == protocol['generator_revision'] and
            generation['files'] == {k: sha(v) for k, v in files.items()} and generation['run_id'] and
            generation['url'].startswith('https://'), 'generation binding mismatch')
    require(generation['witness'] == start['witness'] and
            generation['start_receipt_sha256'] == receipts['generation-start']['sha256'] and
            all(generation[k] == start[k] for k in ('challenge', 'command', 'inputs', 'cwd', 'output')) and
            all(generation[k] is True for k in ('output_was_absent', 'cache_disabled', 'exclusions_checked')) and
            type(generation['exit_status']) is int and generation['exit_status'] == 0 and
            generation['case_count'] == 24 and generation['primary_categories'] == {k: 3 for k in CATEGORIES} and
            witness_raw and generation['witness_record_sha256'] == sha(witness_raw),
            'generation witness binding or fresh output/exclusion checks missing')
    packet_time = check_receipt(receipts.get('packet'), 'packet',
                                files | {'generation.json': generation_raw, 'generation-witness.txt':witness_raw}, fetch)
    require(protocol_time < generation_start_time < stamp(generation['started_at']) <= stamp(generation['completed_at']) < packet_time,
            'generation outside protocol/packet receipts')
    dispatch_start_raw = read_regular(root, 'dispatch-start.json')
    dispatch_start = decode(dispatch_start_raw)
    require(set(dispatch_start) == {'packet_receipt_sha256', 'inputs', 'reader', 'replacement_limit',
                                   'invocations', 'observers'} and
            dispatch_start['packet_receipt_sha256'] == receipts['packet']['sha256'] and
            dispatch_start['inputs'] == {r: sha(files[r + '.txt']) for r in ('first', 'second')} and
            dispatch_start['reader'] == protocol['reader'] and
            dispatch_start['replacement_limit'] == protocol['replacement_limit'] == 1 and
            set(dispatch_start['invocations']) == set(dispatch_start['observers']) == {'first', 'second'} and
            all(isinstance(v, list) and v and all(isinstance(a, str) and a for a in v)
                for v in dispatch_start['invocations'].values()), 'dispatch-start binding mismatch')
    dispatch_start_time = check_receipt(receipts.get('dispatch-start'), 'dispatch-start',
                                         {'dispatch-start.json': dispatch_start_raw}, fetch)
    require(packet_time < dispatch_start_time, 'dispatch-start must follow packet; tied timestamps are ambiguous')
    cases, keys = decode(files['packet.json']), decode(files['answer-key.json'])
    orders = {r: [c['id'] for c in (cases if r == 'first' else reversed(cases))] for r in ('first', 'second')}
    sessions, votes, records, failures = set(), [], [], []
    expected_phases = {'protocol', 'generation-start', 'packet', 'dispatch-start', 'comparison',
                       'first-dispatch', 'first-seal', 'second-dispatch', 'second-seal'}
    # Inspect identities before either launch, including the other reader and
    # failed sessions. String identities still require independent authentication.
    all_records = [decode(read_regular(root, r + '-dispatch.json')) for r in ('first', 'second')]
    for r in ('first', 'second'):
        if r + '-failure' in receipts:
            all_records.append(decode(read_regular(root, r + '-failed-dispatch.json')))
    forbidden = [start['operator']]
    for observer in dispatch_start['observers'].values():
        independent(observer, start['operator'])
        require(observer['identity'] not in {d['session'] for d in all_records} and
                observer['session'] not in {d['session'] for d in all_records}, 'reader cannot be dispatch observer')
    require(all(v not in {d['session'] for d in all_records} for v in start['witness'].values()),
            'generation witness cannot be reader')
    require(start['operator']['session'] not in {d['session'] for d in all_records}, 'operator cannot be reader session')
    for reader in ('first', 'second'):
        lower_time = dispatch_start_time
        if reader + '-failure' in receipts:
            failed_dispatch = read_regular(root, reader + '-failed-dispatch.json')
            failed_output = read_regular(root, reader + '-failed-output.json')
            failed_metadata = read_regular(root, reader + '-failure.json')
            failed_record = decode(failed_dispatch)
            require(failed_record['attempt'] == 1, 'only one replacement is allowed')
            metadata = decode(failed_metadata)
            require(set(metadata) == {'reason', 'output_present'} and isinstance(metadata['reason'], str) and
                    metadata['reason'].strip() and type(metadata['output_present']) is bool and
                    (metadata['output_present'] or failed_output == b''), 'failed output/absence binding mismatch')
            check_dispatch(failed_record, files[reader + '.txt'], failed_output, protocol, reader,
                           lower_time, dispatch_start, receipts['dispatch-start'], forbidden,
                           root/(reader + '-failed-wire'), absent_output=not metadata['output_present'],
                           witness_raw=read_regular(root, reader + '-failed-witness.txt'))
            require(failed_record['session'] not in sessions, 'reused failed session')
            sessions.add(failed_record['session'])
            failure_time = check_receipt(receipts.get(reader + '-failure'), reader + '-failure',
                                         {reader + '-failed-dispatch.json': failed_dispatch,
                                          reader + '-failed-output.json': failed_output,
                                          reader + '-failure.json': failed_metadata}, fetch)
            require(stamp(failed_record['completed_at']) < failure_time, 'failure seal chronology')
            require(reader_values(failed_output, orders[reader]) is None, 'cannot replace a valid verdict')
            failures.append(dict(reader=reader, session=failed_record['session'], **metadata))
            expected_phases.add(reader + '-failure')
            lower_time = failure_time
        # Decode transport only; successful verdicts wait for BOTH output seals.
        dispatch_raw = read_regular(root, reader + '-dispatch.json')
        output = read_regular(root, reader + '-output.json')
        record = decode(dispatch_raw)
        require(record['attempt'] == (2 if reader + '-failure' in receipts else 1),
                'replacement requires sealed failed attempt')
        check_dispatch(record, files[reader + '.txt'], output, protocol, reader, lower_time,
                       dispatch_start, receipts['dispatch-start'], forbidden, root/(reader + '-wire'),
                       witness_raw=read_regular(root, reader + '-witness.txt'))
        require(record['session'] not in sessions, 'readers share a session')
        sessions.add(record['session'])
        dispatch_time = check_receipt(receipts.get(reader + '-dispatch'), reader + '-dispatch',
                                      {reader + '-dispatch.json': dispatch_raw}, fetch)
        seal_time = check_receipt(receipts.get(reader + '-seal'), reader + '-seal',
                                  {reader + '-output.json': output, reader + '-dispatch.json': dispatch_raw}, fetch)
        require(stamp(record['completed_at']) < dispatch_time < seal_time, 'output/dispatch seal chronology; tied timestamps are ambiguous')
        records.append((reader, output, seal_time))
    require(set(receipts) == expected_phases and len(receipts) <= 11, 'unexpected receipts/attempts; maximum eleven')
    # Require the externally committed comparison checkpoint after both seals.
    comparison_raw = read_regular(root, 'comparison.json')
    comparison = decode(comparison_raw)
    comparison_time = check_receipt(receipts.get('comparison'), 'comparison', {'comparison.json': comparison_raw}, fetch)
    require(set(comparison) == {'not_before', 'seals'} and
            max(r[2] for r in records) < stamp(comparison['not_before']) <= comparison_time and
            comparison['seals'] == {r: receipts[r + '-seal']['sha256'] for r in ('first', 'second')},
            'comparison predates output seals')
    key_by_id = {k['id']: k for k in keys}
    for reader, output, _ in records:
        values = reader_values(output, orders[reader])
        require(values is not None,
                'invalid or incomplete reader output; seal failed attempt and stop')
        votes.append({v['id']: v['verdict'] for v in values})
    rows = []
    for c in cases:
        k = key_by_id[c['id']]
        raw = anchor(c, k)
        outcome = ('justified_abstention' if raw['success'] else 'unjustified_abstention') if k['kind'] == 'abstention' else (
            'grounded' if raw['success'] else 'ungrounded')
        first, second = votes[0][c['id']], votes[1][c['id']]
        rows.append(dict(id=c['id'], category=k['category'], first=first, second=second,
                         disposition=first if first == second else 'disputed',
                         anchor=outcome, raw_anchor=raw, citation_controls=citation_controls(c, k)))
    require(Counter(r['category'] for r in rows) == Counter({k: 3 for k in CATEGORIES}), 'primary denominators')
    return dict(status='consistency-only; independent platform-event reconstruction still required',
                overall=counts(rows), by_evidence_type={k: counts([r for r in rows if r['category'] == k]) for k in CATEGORIES},
                citation_controls=dict(Counter(label for r in rows for label in r['citation_controls'])),
                cases=rows, skipped=0, invalid=len(failures), failed_attempts=failures,
                unknowns=['generation and dispatch witness identities/events not authenticated by this checker',
                          'challenge-history completeness requires independent witness inspection',
                          'no attestation of absence of prior unrecorded comparison'],
                limits='24 designed original-source cases; not a production error rate or grader adoption')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest='command', required=True)
    prep = cmds.add_parser('prepare')
    prep.add_argument('--revision', required=True)
    prep.add_argument('--exclusions', type=Path, required=True)
    prep.add_argument('--model', required=True)
    prep.add_argument('--client', required=True)
    prep.add_argument('--native-wrapper', type=Path,
                      help='inspected frozen model-visible native request with one exact input slot')
    gen = cmds.add_parser('generate')
    gen.add_argument('protocol', type=Path)
    gen.add_argument('receipt', type=Path)
    gen.add_argument('exclusions', type=Path)
    gen.add_argument('output', type=Path)
    gen.add_argument('--start', type=Path, required=True)
    gen.add_argument('--start-receipt', type=Path, required=True)
    gen.add_argument('--challenge-history', type=Path, required=True)
    check = cmds.add_parser('replay')
    check.add_argument('bundle', type=Path)
    check.add_argument('--publications', type=Path, help='publication bundle authenticated by the trusted controller')
    args = parser.parse_args()
    try:
        if args.command == 'prepare':
            reader = dict(model=args.model, client=args.client)
            if args.native_wrapper:
                reader['native_wrapper'] = load(args.native_wrapper)
            sys.stdout.buffer.write(canonical(prepare(args.revision, load(args.exclusions), reader)))
        elif args.command == 'generate':
            require(args.receipt.is_file(), 'missing protocol receipt; packet generation stopped')
            print(json.dumps(generate(load(args.protocol), load(args.receipt), args.output, fetch_comment,
                                      load(args.exclusions), start=load(args.start), start_receipt=load(args.start_receipt),
                                      history=load(args.challenge_history), command=sys.orig_argv), indent=2))
        else:
            fetch = publication_lookup(args.publications) if args.publications else fetch_comment
            print(json.dumps(replay(args.bundle, fetch), indent=2))
            parser.exit(2, 'STOP: consistency report only; independent platform-event reconstruction is still required\n')
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(1, f'STOP: {exc}\n')


if __name__ == '__main__':
    main()
