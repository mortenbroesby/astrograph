"""Freeze reviewed pilot inputs and authenticate a retained draft PR receipt."""
from datetime import datetime
import json
from pathlib import Path
import re
import subprocess
import time

import host_capture as host
import offers_replay
import stock
import study
import controls
from compare import digest, parse, require

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PRIVATE = ROOT / 'target/replay-review'
PILOT = PRIVATE / 'workspace-agent-repair-pilot'
ARCHIVE = HERE.parent / 'agent-offers/evidence/freeze.json'
CLAIM = 'f00dd97616ab47b4aa8af4331154017a'
VERSION = 1
DEADLINE = 100
ANSWER_BYTES = 16384
TOOL_TOKENS = 10000
INPUT_KEYS = ('client', 'astrograph', 'node', 'rg', 'catalog', 'watchfiles')
BUDGET = {'deadline_seconds': DEADLINE, 'final_answer_utf8_bytes': ANSWER_BYTES,
          'stock_tool_output_tokens': TOOL_TOKENS, 'effective_context': 475000}
PUBLIC_RUBRIC = {
    'patch': 'Active implementation only, preserve the direct consumer, pass the frozen quantity matrix.',
    'citations': 'Cover current caller, export, active calculation, direct binding and unchanged sibling implementation with exact source.',
    'challenge': 'Accept complete multiline ceiling and negated-floor support; reject signature-only or stale support.',
    'outcomes': 'Complete valid roster qualifies, even with no grounded repairs; infrastructure failure stops dispatch.',
}


def read(path):
    require(path.is_file() and not path.is_symlink(), 'private evidence file')
    return parse(path.read_bytes())


def now_ms():
    return time.time_ns() // 1_000_000


def hex_string(value, length=64):
    return isinstance(value, str) and re.fullmatch(f'[a-f0-9]{{{length}}}', value) is not None


def private(path, exact=False):
    path = path.resolve()
    require(path == PILOT if exact else path.is_relative_to(PRIVATE), 'private pilot path')
    return path


def model_catalog(path, pin):
    host.check_catalog(path, pin)
    model, = [item for item in read(path)['models'] if item['slug'] == stock.MODEL]
    require(model['truncation_policy'] == {'mode': 'tokens', 'limit': TOOL_TOKENS}, 'frozen tool output cap')


def live_pins(paths, pins):
    inputs = {name: Path(path).resolve(strict=True) for name, path in paths.items()}
    for key in ('client', 'astrograph', 'node', 'rg', 'catalog'):
        require(stock.file_digest(inputs[key]) == pins[key], 'pinned executable or catalog drift')
    require(stock.file_digest(inputs['client'].with_name('codex-code-mode-host')) == pins['code_mode_host'],
            'pinned code mode host drift')
    require(host.installed_watchfiles(inputs['watchfiles']) == pins['watchfiles'], 'pinned watcher drift')
    comparator = Path(study.comparator_command('/unused', '/unused')[3]).resolve(strict=True)
    record, = comparator.parent.parent.glob('lib/python*/site-packages/jcodemunch_mcp-*.dist-info/RECORD')
    require(stock.file_digest(comparator) == pins['jcodemunch']
            and stock.file_digest(record) == pins['jcodemunch_record'], 'pinned comparator drift')
    model_catalog(inputs['catalog'], pins['catalog'])
    return inputs


def implementation_pin():
    files = [*sorted(HERE.glob('*.py')), *sorted((HERE.parent / 'agent-offers').glob('*.py')),
             *sorted((ROOT / 'benchmarks/complete-request-preflight').glob('*.py')),
             HERE.parent / 'controls.py']
    return digest({str(path.relative_to(ROOT)): stock.file_digest(path) for path in files})


def prepare_pilot(args):
    pilot = private(args.pilot, exact=True)
    preflight = private(args.preflight)
    grading = private(args.grading_pins)
    labels = read(grading)
    require(isinstance(labels.get('rubric'), (str, dict)) and labels['rubric']
            and isinstance(labels.get('reviewer'), str) and labels['reviewer'].strip(), 'grading pins shape')
    calibration = labels['calibration']
    require(calibration.get('passed') is True and calibration.get('controls')
            and all(value is True for value in calibration['controls'].values())
            and all(value is True for value in calibration['isolation'].values())
            and all(value is True for value in calibration['limits'].values()), 'grader calibration proof')
    fresh, results = offers_replay.receipts(preflight, args.catalog)
    archived = read(ARCHIVE)['reference']
    require(fresh['pins'] == archived['pins'], 'qualified adapter or runtime pins drifted')
    for key in ('wire_sha256', 'session_sha256'):
        require(not ({item[key] for item in fresh['freshness'].values()} &
                     {item[key] for item in archived['freshness'].values()}), 'archived preflight reused')
    require(all(fresh['plans'][arm]['inventory_sha256'] == archived['plans'][arm]['inventory_sha256']
                and results[arm]['passed'] is True for arm in host.ARMS), 'qualified host offers changed')
    paths = {name: str(getattr(args, name).resolve(strict=True)) for name in INPUT_KEYS}
    live_pins(paths, fresh['pins'])
    captures = {arm: read(preflight / arm / 'capture.json') for arm in host.ARMS}
    slots = {}
    for arm, observed in captures.items():
        cmd = observed['command']
        require(cmd[0] == paths['client'] and 'model_catalog_json=' + json.dumps(paths['catalog']) in cmd,
                'staged client settings differ')
        slots[arm] = {'descriptor': observed, 'preflight': fresh['plans'][arm],
                      'receipt_sha256': stock.file_digest(preflight / arm / 'capture.json')}
    pilot.mkdir(mode=0o700, parents=True)
    private_plan = {'version': VERSION, 'claim': CLAIM, 'order': list(host.ARMS), 'budget': BUDGET,
                    'paths': paths, 'pins': fresh['pins'], 'preflight_path': str(preflight),
                    'grading_pins_path': str(grading), 'grading_pins_sha256': stock.file_digest(grading),
                    'preflight_sha256': fresh['evidence_sha256'], 'implementation_sha256': implementation_pin(),
                    'prepared_at_ms': now_ms(), 'slots': slots}
    host.write_json(pilot / 'plan.json', private_plan)
    return {'plan_sha256': stock.file_digest(pilot / 'plan.json'),
            'preflight_sha256': fresh['evidence_sha256'],
            'grading_pins_sha256': private_plan['grading_pins_sha256'], 'budget': BUDGET, 'order': list(host.ARMS)}


def reviewed_plan(plan_path, approval):
    plan = read(plan_path)
    require(plan['version'] == VERSION and plan['claim'] == CLAIM and plan['budget'] == BUDGET
            and plan['order'] == list(host.ARMS), 'pilot contract')
    require(set(approval) == {'version', 'reviewer', 'verdict', 'plan_sha256', 'grading_pins_sha256',
                              'approved_at_ms'} and approval['version'] == VERSION
            and isinstance(approval['reviewer'], str) and approval['reviewer'].strip()
            and approval['verdict'] == 'approved' and approval['plan_sha256'] == stock.file_digest(plan_path)
            and approval['grading_pins_sha256'] == plan['grading_pins_sha256']
            and type(approval['approved_at_ms']) is int
            and plan['prepared_at_ms'] <= approval['approved_at_ms'], 'independent pilot approval')
    return plan


def freeze_pilot(args):
    pilot = private(args.pilot, exact=True)
    approval = read(private(args.approval))
    plan_path = pilot / 'plan.json'
    plan = reviewed_plan(plan_path, approval)
    require(plan['implementation_sha256'] == implementation_pin() and approval['approved_at_ms'] <= now_ms(),
            'reviewed implementation or chronology changed')
    require(stock.file_digest(Path(plan['grading_pins_path'])) == plan['grading_pins_sha256'],
            'grading pin digest changed')
    expected_path = HERE / 'freeze.json'
    require(args.output.resolve() == expected_path, 'publish only the sanitized freeze')
    freeze = {'version': VERSION, 'claim': CLAIM, 'plan_sha256': stock.file_digest(plan_path),
              'approval_sha256': stock.file_digest(args.approval), 'approval': approval,
              'implementation_sha256': plan['implementation_sha256'], 'pins': plan['pins'],
              'preflight_sha256': plan['preflight_sha256'], 'grading_pins_sha256': plan['grading_pins_sha256'],
              'order': plan['order'], 'budget': BUDGET, 'frozen_at_ms': now_ms(),
              'settings': public_settings(plan), 'rubric': PUBLIC_RUBRIC}
    with (pilot / 'approval.json').open('xb') as approved:
        approved.write(args.approval.read_bytes())
    host.write_json(expected_path, freeze)
    return {'freeze_sha256': stock.file_digest(expected_path), 'freeze': freeze}


def public_settings(plan):
    return {'prompt': controls.PROMPT, 'prompt_sha256': controls.PROMPT_PIN, 'fixture_sha256': controls.PIN,
            'client': stock.VERSION, 'model': stock.MODEL, 'reasoning_effort': 'low',
            'tool_mode': 'code_mode_only', 'configured_context': 500000, 'effective_context': 475000,
            'tool_truncation_tokens': TOOL_TOKENS, 'approval_policy': 'never',
            'source': plan['slots']['shell']['preflight']['source'],
            'offers': {arm: {'request': slot['preflight']['request'],
                             'native_inventory_sha256': slot['preflight']['inventory_sha256']}
                       for arm, slot in plan['slots'].items()},
            'jcodemunch': {'profile': 'core', 'surface': 'full', 'freshness': 'strict',
                          'isolated_watcher_version': '1.3.0', 'watcher_debounce_ms': 100, 'ai_summaries': False}}


def publication_time(value):
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    require(parsed.tzinfo is not None, 'publication timezone')
    # GitHub's timestamp has seconds of precision. Require dispatch after
    # the complete publication second, never merely a time in the same second.
    return int(parsed.timestamp()) * 1000


def verify_publication(pilot, freeze_path, publication_path):
    plan_path = pilot / 'plan.json'
    freeze, publication = read(freeze_path), read(publication_path)
    plan = reviewed_plan(plan_path, freeze['approval'])
    require(read(pilot / 'approval.json') == freeze['approval']
            and stock.file_digest(pilot / 'approval.json') == freeze['approval_sha256'],
            'independent approval receipt drift')
    require(freeze['claim'] == CLAIM and freeze['plan_sha256'] == stock.file_digest(plan_path)
            and freeze['implementation_sha256'] == plan['implementation_sha256']
            and freeze['pins'] == plan['pins'] and freeze['preflight_sha256'] == plan['preflight_sha256']
            and freeze['grading_pins_sha256'] == plan['grading_pins_sha256']
            and freeze['budget'] == BUDGET and freeze['order'] == list(host.ARMS)
            and freeze['settings'] == public_settings(plan) and freeze['rubric'] == PUBLIC_RUBRIC
            and type(freeze['frozen_at_ms']) is int and freeze['approval']['approved_at_ms'] <= freeze['frozen_at_ms'],
            'published freeze differs from reviewed plan')
    require(isinstance(publication.get('number'), int) and publication['number'] > 0
            and publication.get('draft') is True and publication.get('state') == 'open'
            and publication['base']['ref'] == 'main'
            and publication['head']['repo']['full_name'].lower() == 'mortenbroesby/astrograph'
            and publication['base']['repo']['full_name'].lower() == 'mortenbroesby/astrograph',
            'draft PR publication receipt')
    sha = publication['head']['sha']
    require(hex_string(sha, 40) and publication['html_url'] ==
            f"https://github.com/mortenbroesby/astrograph/pull/{publication['number']}",
            'immutable draft PR head')
    body = publication.get('body')
    require(isinstance(body, str) and sha in body
            and ('#225' in body or 'https://github.com/mortenbroesby/astrograph/issues/225' in body),
            'draft PR body links freeze and issue')
    published_ms = publication_time(publication['created_at'])
    require(freeze['frozen_at_ms'] // 1000 <= published_ms // 1000, 'draft publication predates freeze')
    return plan, {'commit': sha, 'url': publication['html_url'], 'at_ms': published_ms,
                  'freeze_sha256': stock.file_digest(freeze_path),
                  'publication_sha256': stock.file_digest(publication_path)}


def bind_local_commit(freeze_path, commit):
    require(freeze_path.resolve() == HERE / 'freeze.json', 'freeze must be in the pilot checkout')
    relative = freeze_path.resolve().relative_to(ROOT)
    command = ['git', '-C', str(ROOT)]
    require(subprocess.check_output([*command, 'rev-parse', 'HEAD']).decode().strip() == commit
            and subprocess.check_output([*command, 'show', f'{commit}:{relative}']) == freeze_path.read_bytes()
            and not subprocess.check_output([*command, 'status', '--porcelain', '--untracked-files=no']).strip(),
            'clean local draft head required')
