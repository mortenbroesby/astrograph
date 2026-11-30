#!/usr/bin/env python3
"""Check the recorded receipt against the retained Codex turn events."""
import json
import shlex
import sys
from pathlib import Path

base = Path(__file__).resolve().parent
receipt = json.loads((base / 'agent.json').read_text())
event_path = Path(sys.argv[1]) if len(sys.argv) > 1 else base / 'codex-events.jsonl'
events = [json.loads(line) for line in event_path.read_text().splitlines()]
completed = [event['item'] for event in events if event['type'] == 'item.completed']
commands = [item for item in completed if item['type'] == 'command_execution']
assert len(commands) == len(receipt['commands']), 'command count differs'
for item, recorded in zip(commands, receipt['commands']):
    shell = shlex.split(item['command'])
    assert shell[:2] == ['/bin/zsh', '-lc'], 'unexpected shell invocation'
    argv = shlex.split(shell[2])
    assert argv[0] == './astrograph' and ['astrograph', *argv[1:]] == recorded['argv'], 'command differs'
    assert item['status'] == 'completed' and item['exit_code'] == recorded['exit_code'], 'status differs'
    output = item['aggregated_output']
    if not isinstance(recorded['stdout'], str):
        output = json.loads(output)
    assert output == recorded['stdout'], 'output differs'
messages = [item['text'] for item in completed if item['type'] == 'agent_message']
assert messages and messages[-1] == receipt['answer'], 'final answer differs'
assert events[-1]['type'] == 'turn.completed', 'turn did not complete'
print(f'OK: {len(commands)} commands and final answer match retained events')
