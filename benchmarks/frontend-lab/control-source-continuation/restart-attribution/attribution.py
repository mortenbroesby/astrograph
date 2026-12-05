"""Offline sanitized attribution. Collection reads pinned local tar members, never extracts."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import tarfile

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
LABELS = STUDY.parent / 'trace-held-out-controls/source-labels.json'
ARCHIVE_SHA = '6ce49766df16fe1e00c2387eea1591b4757fb966aba2b1d21653a673bc0e0c41'
RECORDS_SHA = '67aba34f16f7d5a1d1dcbadeb08d978dd1ab32b0ce53660ab4fa728aeb04ccb4'
LINK = re.compile(r'\[([^\]\n]+)\]\(([^\s()]+)\)')
LOCATION = re.compile(r'(.+?)#L(\d+)(?:-L(\d+))?$')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def walk(value, trail=''):
    if isinstance(value, dict):
        yield trail, value
        for key, child in value.items():
            yield from walk(child, trail + '/' + key)
    elif isinstance(value, list):
        for i, child in enumerate(value):
            yield from walk(child, trail + '/' + str(i))


def output_text(output):
    if isinstance(output, str):
        return output
    return '\n'.join(item['text'] for item in output if item.get('type') in ('input_text', 'text'))


def citations(raw):
    result = []
    for match in LINK.finditer(raw.decode()):
        coordinate = LOCATION.fullmatch(match[2])
        if coordinate:
            path, first, last = coordinate.groups()
            result.append(dict(path=path, start=int(first), end=int(last or first),
                               label_range_disagrees=bool(re.search(r'\d+[–-]\d+', match[1]) and not last)))
    return result


def covered(fact, locations):
    actual = {line for c in locations if c['path'] == fact['path']
              for line in range(c['start'], c['end'] + 1)}
    return any(all(set(range(a, b + 1)) <= actual for a, b in alt) for alt in fact['alternatives'])


def collect(inputs):
    config = read(inputs)['limit_experiment']
    archive = Path(config['archive'])
    assert sha(archive.read_bytes()) == ARCHIVE_SHA == config['sha256'], 'archive identity'
    labels = read(LABELS)['interactions']
    summary = read(STUDY / 'limit-sessions.json')
    with tarfile.open(archive) as tar:
        names = {m.name: m for m in tar.getmembers()}

        def raw(name):
            member = names[name]
            assert member.isfile(), 'non-file evidence'
            return tar.extractfile(member).read()

        def obj(name):
            return json.loads(raw(name))

        roster = obj('roster.json')
        assert sha(raw('roster.json')) == summary['roster_sha256']
        assert sha(LABELS.read_bytes()) == roster['labels_sha256']
        assert sha(raw('blind/grades.json')) == summary['grades_sha256']
        grades = {g['id']: g for g in obj('blind/grades.json')}
        keys = {k['slot']: k['id'] for k in obj('blind-key.json')}
        records = []
        for slot, old in zip(roster['slots'], summary['attempts'], strict=True):
            number, stage = slot['slot'], slot['stage']
            assert (number, slot['condition'], slot['interaction'], slot['variant']) == (
                old['slot'], old['condition'], old['interaction'], old['variant'])
            case = labels[slot['interaction']]
            facts = case['tasks'][slot['variant']]
            corpus_prefix = stage + '/corpus/'
            inventory = {n[len(corpus_prefix):]: blob(raw(n)) for n, m in names.items()
                         if n.startswith(corpus_prefix) and m.isfile()}
            assert len(inventory) == slot['manifest']['files']
            assert sha(json.dumps(inventory, sort_keys=True).encode()) == slot['manifest']['manifest_sha256']
            assert slot['manifest'] == case['source_pins'][slot['variant']]
            answer = raw(stage + '/answer')
            grade = grades[keys[number]]
            assert sha(answer) == old['answer_sha256'] == grade['answer_sha256']
            assert grade['source_manifest_sha256'] == slot['manifest']['manifest_sha256']
            assert grade['criteria_sha256'] == summary['roster_sha256']
            assert sha(raw(stage + '/plan.json')) == slot['plan_sha256']
            terminal = raw(stage + '/terminal.json')
            assert sha(terminal) == old['terminal_sha256']
            trace_name, = [n for n in names if n.startswith(stage + '/traces/') and n.endswith('/trace.jsonl')]
            trace_raw = raw(trace_name)
            assert sha(trace_raw) == old['trace_sha256']
            trace = [json.loads(line) for line in trace_raw.splitlines()]
            trace_base = trace_name.rsplit('/', 1)[0] + '/'
            calls, requests = [], []
            for event in trace:
                p = event['payload']
                if p['type'] == 'inference_started':
                    request_name = trace_base + p['request_payload']['path']
                    requests.append((event['seq'], request_name, obj(request_name)))
                elif p['type'] == 'tool_call_started':
                    calls.append(dict(id=p['tool_call_id'], name=p['kind'].get('name', p['kind']['type']), start=event['seq']))
                elif p['type'] == 'tool_call_ended':
                    call, = [c for c in calls if c['id'] == p['tool_call_id']]
                    result_name = trace_base + p['result_payload']['path']
                    call.update(end=event['seq'], result_name=result_name)
            assert [c['name'] for c in calls] == old['selected_tools']
            tool_spans, shell_lines, receipts = [], [], []
            for index, call in enumerate(calls, 1):
                result_raw = raw(call['result_name'])
                result = json.loads(result_raw)['response_item']
                assert result['call_id'] == call['id']
                deliveries = [(seq, name, item) for seq, name, request in requests
                              for item in request.get('input', [])
                              if item.get('type') == 'function_call_output' and item.get('call_id') == call['id']]
                assert deliveries, 'missing subsequent provider input'
                for seq, name, item in deliveries:
                    assert seq > call['end'] and item['output'] == result['output'], 'delivery not byte-equivalent'
                seq, request_name, _ = deliveries[0]
                text = output_text(result['output'])
                receipt = dict(call=index, tool=call['name'], result_event=call['end'],
                               provider_input_event=seq, result_payload_sha256=sha(result_raw),
                               provider_input_sha256=sha(raw(request_name)), output_sha256=sha(text.encode()))
                invocation = next(e['payload'] for e in trace if e['seq'] == call['start'])
                invoked = obj(trace_base + invocation['invocation_payload']['path'])
                if call['name'] != 'exec_command':
                    receipt['arguments'] = json.loads(invoked['payload']['arguments'])
                receipts.append(receipt)
                if call['name'] == 'exec_command':
                    # Bind whole contiguous numbered blocks, not isolated equal-looking lines.
                    command_text = json.dumps(invoked)
                    blocks, block = [], []
                    for line in text.splitlines():
                        match = re.fullmatch(r'\s*(\d+)\t(.*)', line)
                        if not match or (block and int(match[1]) != block[-1][0] + 1):
                            if block:
                                blocks.append(block)
                                block = []
                        if match:
                            block.append((int(match[1]), match[2]))
                    if block:
                        blocks.append(block)
                    for block in blocks:
                        matches = []
                        for path in {f['path'] for f in facts}:
                            if path not in command_text:
                                continue
                            source = raw(corpus_prefix + path).decode().splitlines()
                            if all(1 <= n <= len(source) and content == source[n-1] for n, content in block):
                                matches.append(path)
                        assert len(matches) <= 1, 'ambiguous shell source block'
                        for path in matches:
                            shell_lines.extend(dict(path=path,start=n,end=n,call=index) for n,_ in block)
                    continue
                if '\nOutput:\n' not in text:
                    continue
                try:
                    value = json.loads(text.split('\nOutput:\n', 1)[1])
                except json.JSONDecodeError:
                    continue
                for trail, span in walk(value):
                    if not {'path', 'start_byte', 'end_byte', 'excerpt'} <= span.keys():
                        continue
                    source = raw(corpus_prefix + span['path'])
                    a, b = span['start_byte'], span['end_byte']
                    assert source[a:b] == span['excerpt'].encode(), 'wrong source excerpt'
                    assert span['start_line'] == 1 + source[:a].count(b'\n')
                    assert span['end_line'] == 1 + source[:max(a, b-1)].count(b'\n')
                    tool_spans.append(dict(path=span['path'], start=span['start_line'], end=span['end_line'],
                                           start_byte=a, end_byte=b, source_sha256=sha(source[a:b]),
                                           file_sha256=sha(source), call=index, field=trail))
            public_facts = []
            for fact in facts:
                source = raw(corpus_prefix + fact['path'])
                assert blob(source) == fact['blob']
                lines = source.splitlines(keepends=True)
                for line_alt, byte_alt in zip(fact['alternatives'], fact['byte_alternatives'], strict=True):
                    for (a,b), (start,end) in zip(line_alt, byte_alt, strict=True):
                        assert sum(map(len,lines[:a-1])) == start
                        assert sum(map(len,lines[:b])) - (1 if lines[b-1].endswith(b'\n') else 0) == end
                public_facts.append({k: fact[k] for k in ('id','path','blob','expected','alternatives','byte_alternatives')} |
                                    dict(file_sha256=sha(source)))
            records.append(dict(slot=number, condition=slot['condition'], interaction=slot['interaction'],
                                variant=slot['variant'], manifest=slot['manifest'], answer_sha256=sha(answer),
                                trace_sha256=sha(trace_raw), plan_sha256=slot['plan_sha256'],
                                historical_grade=old['grade'], historical_missing=old['missing_cited_facts'],
                                historical_support=grade['supporting_claim_indices'], facts=public_facts,
                                citations=citations(answer), tool_spans=tool_spans,
                                shell_lines=sorted({(s['path'],s['start'],s['call']) for s in shell_lines}),
                                receipts=receipts))
        return dict(archive_sha256=ARCHIVE_SHA, roster_sha256=summary['roster_sha256'],
                    labels_sha256=sha(LABELS.read_bytes()), grades_sha256=summary['grades_sha256'],
                    provider_dispatches=0, records=records)


def replay(data):
    assert data['archive_sha256'] == ARCHIVE_SHA
    assert data['labels_sha256'] == sha(LABELS.read_bytes())
    assert [r['slot'] for r in data['records']] == [1,2,3,4]
    results = []
    labels = read(LABELS)['interactions']
    for row in data['records']:
        case = labels[row['interaction']]
        assert row['manifest'] == case['source_pins'][row['variant']]
        expected = case['tasks'][row['variant']]
        assert [{k:f[k] for k in ('id','path','blob','expected','alternatives','byte_alternatives')} for f in row['facts']] == expected
        assert [c['arguments'].get('limit') for c in row['receipts'] if c.get('arguments',{}).get('mode') == 'occurrences'] == [20,10]
        receipts = {r['call']: r for r in row['receipts']}
        for span in row['tool_spans']:
            matching_files = {f['file_sha256'] for f in row['facts'] if f['path']==span['path']}
            if matching_files:
                assert span['file_sha256'] in matching_files, 'wrong file identity'
            receipt = receipts[span['call']]
            assert receipt['tool'] != 'exec_command'
            assert receipt['provider_input_event'] > receipt['result_event'], 'unsubstantiated delivery'
            assert all(re.fullmatch('[a-f0-9]{64}', receipt[key]) for key in (
                'result_payload_sha256','provider_input_sha256','output_sha256')), 'missing delivery receipt'
        facts = []
        for fact in row['facts']:
            spans = [s for s in row['tool_spans'] if s['path'] == fact['path']]
            shell = [dict(path=p,start=n,end=n,call=c) for p,n,c in row['shell_lines']]
            full = covered(fact, row['citations'])
            missing_lines = []
            cited = {n for c in row['citations'] if c['path'] == fact['path'] for n in range(c['start'],c['end']+1)}
            for a,b in fact['alternatives'][0]:
                missing_lines.extend(n for n in range(a,b+1) if n not in cited)
            facts.append(dict(id=fact['id'], path=fact['path'],
                retrieval='observed source spans' if covered(fact,spans) else 'partial or unknown; raw pre-serialization retrieval absent',
                relationship=('adapter returned active import and hook object; source relation verified, model resolution unknown'
                              if fact['id'] in ('active-flight-hook','hook-exposes-command') else
                              'source relation verified at labeled anchors; internal resolution unobserved'),
                serialization='complete required lines' if covered(fact,spans) else 'partial or absent required lines',
                tool_delivery=covered(fact,spans), tool_calls=sorted({s['call'] for s in spans}),
                shell_delivery=covered(fact,shell),
                shell_calls=sorted({s['call'] for s in shell if s['path']==fact['path']}),
                exact_destination_citation_support=full, missing_citation_lines=missing_lines,
                historical_support=bool(row['historical_support'].get(fact['id'])),
                answer_fact=('omitted' if fact['id']=='hook-exposes-command' or (row['slot']==3 and fact['id']=='active-grid-rule') else 'stated correctly'),
                contradiction=False, model_interpretation='unknown; no hidden reasoning attribution'))
        assert [f['id'] for f in facts if not f['exact_destination_citation_support']] == row['historical_missing'], 'independent citation audit disagrees'
        assert all(f['exact_destination_citation_support']==f['historical_support'] for f in facts)
        results.append(dict(slot=row['slot'], condition=row['condition'], variant=row['variant'],
                            historical_grade=row['historical_grade'], historical_cited=sum(f['historical_support'] for f in facts),
                            exact_destination_cited=sum(f['exact_destination_citation_support'] for f in facts), facts=facts))
    return dict(decision='revise', provider_dispatches=0, rows=results)


def negative_controls(data):
    bad = copy.deepcopy(data)
    row = bad['records'][0]
    assert covered(row['facts'][2], row['citations'])
    for cite in row['citations']:
        if cite['path'] == row['facts'][2]['path'] and cite['start'] == 8:
            cite['path'] = 'demos/browser-instrument/single-press-pattern.ts'
    assert not covered(row['facts'][2], row['citations']), 'wrong-source citation accepted'
    bad = copy.deepcopy(data)
    bad['records'][1]['receipts'][2]['provider_input_sha256'] = ''
    try:
        replay(bad)
    except AssertionError as error:
        assert str(error) == 'missing delivery receipt'
    else:
        raise AssertionError('unsubstantiated delivery accepted')
    return ['wrong-source citation rejected', 'unsubstantiated delivery rejected']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify-archive', type=Path, help='verify the tracked records against the archive in local inputs.json')
    parser.add_argument('--require-complete', action='store_true', help='reproduce the retained whole-answer failure')
    args = parser.parse_args()
    assert sha((HERE / 'records.json').read_bytes()) == RECORDS_SHA, 'sanitized record identity'
    data = read(HERE / 'records.json')
    if args.verify_archive:
        assert json.loads(json.dumps(collect(args.verify_archive))) == data, 'private archive and sanitized records differ'
    result = replay(data)
    result['negative_controls'] = negative_controls(data)
    assert result == read(HERE / 'results.json'), 'derived results changed'
    print(json.dumps(dict(decision=result['decision'], slots=[dict(slot=r['slot'], historical=r['historical_cited'],
          exact_destination=r['exact_destination_cited'], required=len(r['facts'])) for r in result['rows']],
          negative_controls=result['negative_controls'], provider_dispatches=0), indent=2))

    if args.require_complete:
        assert all(r['exact_destination_cited']==len(r['facts']) for r in result['rows']), 'retained citation requirement still fails: 5/5, 3/6, 4/5, 3/6'
