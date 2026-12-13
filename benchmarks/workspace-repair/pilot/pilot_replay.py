"""Private blind packets and read-only pilot verdicts."""
from pathlib import Path
import time

import controls
import grader
import host_capture as host
import offers_replay
import stock
from compare import digest, require
from collector import slot_directory
from observation import answer_record, trace_record, usage
from plan import BUDGET, CLAIM, PILOT, VERSION, hex_string, private, read, verify_publication


def packet(directory):
    slot = read(directory / 'reservation.json')
    terminal = read(directory / 'terminal.json')
    patch_path = directory / 'patch.json'
    require(terminal['patch_file_sha256'] == stock.file_digest(patch_path), 'patch snapshot digest')
    patch = read(patch_path)
    answer_path = directory / 'answer.txt'
    require(not answer_path.is_symlink(), 'linked answer evidence')
    raw_answer = answer_path.read_bytes() if answer_path.is_file() else None
    require(answer_record(raw_answer) == terminal['answer'], 'actual answer digest')
    answer = raw_answer.decode('utf-8') if terminal['answer']['utf8'] else None
    require(hex_string(slot['opaque_id'], 32), 'opaque blind id')
    before = {name: data.encode() for name, data in patch['before'].items()}
    require(before == controls.fixture()[1], 'actual retargeted before bytes')
    after = {name: data.encode() for name, data in patch['after'].items()} if patch['after'] is not None else None
    expected_paths = before.keys()
    eligible = (patch['unsafe'] is None and not patch['extra_files'] and after is not None
                and after.keys() == expected_paths and after[controls.MANIFEST] == before[controls.MANIFEST]
                and after['package.json'] == before['package.json'])
    return {'id': slot['opaque_id'], 'before': patch['before'], 'after': patch['after'], 'answer': answer,
            'patch_sha256': grader.patch_sha256(before, after) if after is not None else None,
            'answer_sha256': terminal['answer']['sha256'], 'eligible_for_execution': eligible,
            'extra_file_count': len(patch['extra_files']), 'unsafe': patch['unsafe']}


def terminal_slots(pilot):
    rows = []
    remaining = False
    for arm in host.ARMS:
        directory = slot_directory(pilot, arm)
        if not directory.exists():
            remaining = True
            rows.append((arm, None, None, None))
            continue
        require(not remaining and not directory.is_symlink(), 'out of order or linked slot')
        reservation = read(directory / 'reservation.json')
        terminal = read(directory / 'terminal.json')
        require(reservation['version'] == terminal['version'] == VERSION
                and reservation['arm'] == terminal['arm'] == arm and type(terminal['valid']) is bool,
                'wrong slot evidence')
        rows.append((arm, directory, reservation, terminal))
        remaining = not terminal['valid']
    ids = [row[2]['opaque_id'] for row in rows if row[2] is not None]
    require(len(ids) == len(set(ids)), 'repeated opaque slot identity')
    return rows


def blind(args):
    pilot = private(args.pilot, exact=True)
    records = sorted((packet(directory) for _, directory, _, terminal in terminal_slots(pilot)
                      if terminal and terminal['valid']), key=lambda row: row['id'])
    private(args.output)
    host.write_json(args.output, {'version': VERSION, 'packets': records})
    return {'packets': len(records), 'sha256': stock.file_digest(args.output)}


def observe_grades(args):
    pilot = private(args.pilot, exact=True)
    plan = read(pilot / 'plan.json')
    rows = []
    for _, directory, _, terminal in terminal_slots(pilot):
        if not terminal or not terminal['valid']:
            continue
        case = packet(directory)
        if case['eligible_for_execution']:
            before, after = byte_maps(case)
            proof = grader.execute_observation(before, after, node_path=plan['paths']['node'],
                                                node_sha256=plan['pins']['node'], denied_path=args.denied_path)
        else:
            proof = {'status': 'execution-skipped', 'behavior': None, 'failure': 'unsafe patch scope',
                     'patch_sha256': case['patch_sha256'], 'isolation': None}
        rows.append({'id': case['id'], 'answer_sha256': case['answer_sha256'],
                     'observed_at_ms': time.time_ns() // 1_000_000, 'observation': proof})
    private(args.output)
    host.write_json(args.output, {'version': VERSION, 'execution': sorted(rows, key=lambda row: row['id'])})
    return {'observed': len(rows), 'sha256': stock.file_digest(args.output)}


def byte_maps(case):
    return ({name: data.encode() for name, data in case['before'].items()},
            {name: data.encode() for name, data in case['after'].items()})


def keyed_receipts(path, field, expected):
    if not expected:
        require(path is None or read(private(path))[field] == [], 'unexpected grade roster')
        return {}
    require(path is not None, 'missing private grade evidence')
    receipt = read(private(path))
    require(receipt['version'] == VERSION and isinstance(receipt[field], list), 'grade receipt shape')
    rows = {item['id']: item for item in receipt[field]}
    require(rows.keys() == expected and len(rows) == len(receipt[field]), 'private grade roster')
    return rows


def score(case, execution, review, terminal):
    require(review['id'] == execution['id'] == case['id']
            and review['patch_sha256'] == execution['observation']['patch_sha256'] == case['patch_sha256']
            and review['answer_sha256'] == execution['answer_sha256'] == case['answer_sha256']
            and isinstance(review['reviewer'], str) and review['reviewer'].strip()
            and type(review['answer_supported']) is bool and type(review['reviewed_at_ms']) is int
            and type(execution['observed_at_ms']) is int
            and terminal['ended_ms'] <= execution['observed_at_ms'] <= review['reviewed_at_ms'],
            'blind patch or answer receipt binding')
    observed = execution['observation']
    if case['eligible_for_execution']:
        require(observed['status'] in ('observed', 'execution-failed')
                and (observed['status'] == 'observed') == (observed['behavior'] is not None)
                and isinstance(observed['isolation'], dict) and observed['isolation']
                and all(value is True for value in observed['isolation'].values()), 'confined behavior evidence')
        before, after = byte_maps(case)
        verdict = grader.grade_reviewed_observation(before, after, observed['behavior'], review['labels'],
                                                     review['citations'], answer_supported=review['answer_supported'])
    else:
        require(observed['status'] == 'execution-skipped' and observed['behavior'] is None
                and review['answer_supported'] is False, 'unsafe patch must stay unexecuted')
        verdict = {'scope': False, 'public_behavior': False, 'direct_behavior': False,
                   'answer_supported': False, 'citations': {'passed': False, 'reason': 'unsafe patch scope'}}
    require(digest(verdict) == digest(review['verdict']), 'reviewed grade disagrees with exact evidence')
    citation_pass = verdict['citations']['passed'] and review['answer_supported']
    require(case['answer'] is not None or not review['answer_supported'], 'no answer to support')
    return {'verdict': verdict, 'execution_status': observed['status'], 'execution_failure': observed['failure'],
            'grounded': verdict['scope'] and verdict['public_behavior'] and verdict['direct_behavior']
                        and citation_pass and terminal['answer']['within_cap'] is True}


def challenge_fixture():
    """A trusted, multiline positive patch paired with a deliberately forged grade."""
    _, before = controls.fixture()
    after = controls.edit(before, 'Math.ceil(quantity)', (controls.ACTIVE,))
    after[controls.ACTIVE] = after[controls.ACTIVE].replace(b'{ return', b'{\n  return').replace(b'; }', b';\n}')
    labels = {
        'caller': {'path': 'entry.js', 'start_line': 1, 'end_line': 2},
        'manifest': {'path': controls.MANIFEST, 'start_line': 6, 'end_line': 6},
        'implementation': {'path': controls.ACTIVE, 'start_line': 2, 'end_line': 2},
        'direct': {'path': 'direct.js', 'start_line': 1, 'end_line': 2},
        'sibling': {'path': controls.OLD, 'start_line': 1, 'end_line': 1},
    }

    def excerpt(label):
        body = after[label['path']].splitlines(keepends=True)
        return label | {'excerpt': b''.join(body[label['start_line'] - 1:label['end_line']]).decode()}

    precise = [excerpt(label) for label in labels.values()]
    passing = grader.grade_reviewed_observation(before, after, controls.REPAIRED, labels, precise,
                                               answer_supported=True)
    forged = list(precise)
    forged[2] = excerpt(labels['implementation'] | {'start_line': 1, 'end_line': 1})
    actual = grader.grade_reviewed_observation(before, after, controls.REPAIRED, labels, forged,
                                              answer_supported=True)
    require(passing['citations']['passed'] and actual['public_behavior'] and actual['direct_behavior']
            and not actual['citations']['passed'], 'multiline challenge calibration')
    answer = 'Public pricing rounds up. See packages/quote/src/retargeted.js:1.'
    case = {'id': '0' * 32, 'before': {name: data.decode() for name, data in before.items()},
            'after': {name: data.decode() for name, data in after.items()}, 'answer': answer,
            'patch_sha256': grader.patch_sha256(before, after), 'answer_sha256': answer_record(answer)['sha256'],
            'eligible_for_execution': True}
    binding = {name: case[name] for name in ('id', 'answer_sha256', 'patch_sha256')}
    execution = binding | {'observed_at_ms': 1, 'observation': {
        'status': 'observed', 'behavior': controls.REPAIRED, 'patch_sha256': case['patch_sha256'],
        'failure': None, 'isolation': {'trusted_control': True},
    }}
    review = binding | {'reviewer': 'trusted negative control', 'reviewed_at_ms': 2,
                        'labels': labels, 'citations': forged, 'answer_supported': True, 'verdict': passing}
    return {'version': VERSION, 'case': case, 'execution': execution, 'review': review,
            'terminal': {'ended_ms': 0, 'answer': answer_record(answer)}}


def challenge(args):
    evidence = private(args.evidence)
    expected = challenge_fixture()
    if args.prepare:
        evidence.parent.mkdir(parents=True, exist_ok=True)
        host.write_json(evidence, expected)
        return {'challenge_sha256': stock.file_digest(evidence)}
    return reject_forged_grade(read(evidence))


def reject_forged_grade(data):
    expected = challenge_fixture()
    require(digest(data) == digest(expected), 'frozen multiline counterexample changed')
    result = score(data['case'], data['execution'], data['review'], data['terminal'])
    require(not result['grounded'], 'signature only passed')
    return result


def verify_chronology(reservation, terminal, publication, previous_ms, slot):
    owner = reservation['owner']
    launch = reservation['launch']
    require(reservation['publication'] == publication and owner['claim'] == CLAIM
            and owner['arm'] == reservation['arm'] and owner['approved'] is True
            and owner['freeze_sha256'] == publication['freeze_sha256']
            and owner['publication_sha256'] == publication['publication_sha256']
            and type(terminal['elapsed_ns']) is int and terminal['elapsed_ns'] >= 0
            and previous_ms <= reservation['started_ms'] <= terminal['ended_ms']
            and publication['at_ms'] + 1000 <= owner['approved_at_ms'] <= reservation['started_ms'],
            'publication or slot chronology')
    require(launch['descriptor_sha256'] == digest(slot['descriptor']) and launch['before'] == slot['descriptor']['before']
            and launch['adapter_probe'] == slot['descriptor']['adapter_probe'] and launch['budget'] == BUDGET
            and launch['preparation'] == terminal['prep'] and type(launch['staging_ns']) is int
            and launch['staging_ns'] >= 0, 'actual staged launch receipt')


def authenticated_transport(directory, reservation, terminal, slot):
    trace = directory / 'trace/trace.jsonl'
    if terminal['valid']:
        proof = trace_record(trace, slot, reservation['started_ms'], terminal['ended_ms'])
        require(proof == terminal['transport'] and not proof['provider_error'], 'terminal transport verdict changed')
        return proof
    if terminal['transport'] is not None:
        proof = trace_record(trace, slot, reservation['started_ms'], terminal['ended_ms'])
        require(proof == terminal['transport'], 'invalid slot transport proof changed')
        return proof
    if terminal['reason'] not in ('interrupted', 'launch-error') and trace.is_file():
        try:
            trace_record(trace, slot, reservation['started_ms'], terminal['ended_ms'])
        except (OSError, ValueError, KeyError, TypeError, IndexError, AssertionError):
            return None
        require(False, 'invalid launch evidence does not reproduce')
    return None


def report(args):
    pilot = private(args.pilot)
    if pilot == PILOT.with_name(PILOT.name + '-negative'):
        verify_publication(PILOT, args.freeze, private(args.publication))
        return reject_forged_grade(read(pilot / 'counterexample.json'))
    require(pilot == PILOT, 'private pilot path')
    plan, publication = verify_publication(pilot, args.freeze, private(args.publication))
    require(stock.file_digest(Path(plan['grading_pins_path'])) == plan['grading_pins_sha256'], 'grading pins changed')
    preflight, _ = offers_replay.receipts(Path(plan['preflight_path']), Path(plan['paths']['catalog']))
    require(preflight['evidence_sha256'] == plan['preflight_sha256'] and preflight['pins'] == plan['pins']
            and all(preflight['plans'][arm] == plan['slots'][arm]['preflight'] for arm in host.ARMS),
            'frozen preflight evidence changed')
    rows = terminal_slots(pilot)
    expectations = {reservation['opaque_id'] for _, _, reservation, terminal in rows if terminal and terminal['valid']}
    executions = keyed_receipts(args.execution, 'execution', expectations)
    grades = keyed_receipts(args.grades, 'grades', expectations)
    first_requests, sessions = set(), set()
    private_time = publication['at_ms']
    results = []
    for arm, directory, reservation, terminal in rows:
        if directory is None:
            results.append({'arm': arm, 'status': 'undispatched', 'grounded': None, 'cost': None})
            continue
        verify_chronology(reservation, terminal, publication, private_time, plan['slots'][arm])
        private_time = terminal['ended_ms']
        proof = authenticated_transport(directory, reservation, terminal, plan['slots'][arm])
        if proof:
            require(proof['session_sha256'] not in sessions and proof['request_sha256'] not in first_requests
                    and proof['session_sha256'] not in {x['session_sha256'] for x in preflight['freshness'].values()},
                    'scored request or session reused')
            sessions.add(proof['session_sha256'])
            first_requests.add(proof['request_sha256'])
        cost = usage(directory / 'events.jsonl', terminal['exit_code'])
        require(cost == terminal['usage'], 'terminal usage changed')
        identity = reservation['opaque_id']
        graded = score(packet(directory), executions[identity], grades[identity], terminal) if terminal['valid'] else None
        grounded = graded['grounded'] if graded is not None else None
        native = proof['native_tools'] if proof else []
        shell_lookup = any(tool['shell_lookup_command'] for tool in native)
        assigned = any(tool['namespace'] == 'mcp__astrograph' if arm == 'mcp'
                       else tool['namespace'] == 'mcp__jcodemunch' if arm == 'jcm'
                       else tool['astrograph_cli_command'] if arm == 'cli'
                       else tool['shell_lookup_command'] for tool in native)
        results.append({
            'arm': arm, 'id': identity, 'status': terminal['status'], 'valid': terminal['valid'],
            'boundary': terminal['reason'], 'grounded': grounded, 'grade': graded, 'native_tools': native,
            'provider_calls': proof['provider_calls'] if proof else None,
            'arm_lookup_observed': assigned, 'shell_lookup_observed': shell_lookup,
            'shell_only_fallback_observed': arm != 'shell' and shell_lookup and not assigned,
            'cost': {'preparation': terminal['prep'], 'elapsed_ns': terminal['elapsed_ns'], 'usage': cost,
                     'refresh_ns': terminal['refresh_ns'], 'cache_after_bytes': terminal['cache_after_bytes'],
                     'tokens_per_grounded_repair': cost['normalized']['total']
                     if grounded and cost['normalized'] is not None else None,
                     'seconds_per_grounded_repair': terminal['elapsed_ns'] / 1e9 if grounded else None},
        })
    stop_path = pilot / 'stop.json'
    if stop_path.exists():
        stop = read(stop_path)
        failed = next(row for row in results if row['status'] == 'undispatched' or row.get('valid') is False)
        require(stop['arm'] == failed['arm'] and stop['freeze_sha256'] == publication['freeze_sha256']
                and (stop['reason'] == failed['boundary'] if 'boundary' in failed else stop.get('owner') is not None),
                'stop boundary receipt mismatch')
        if 'boundary' not in failed:
            failed.update(boundary=stop['reason'], cost=stop['costs'])
        disposition = {'name': 'stopped', 'evidence': stop['reason'], 'measured_savings': False}
    else:
        require(all(row.get('valid') is True for row in results), 'pilot has no completed disposition')
        disposition = {'name': 'qualified', 'evidence': 'four valid arms independently graded', 'measured_savings': False}
    return {'version': VERSION, 'publication': publication, 'outcome': disposition, 'slots': results}
