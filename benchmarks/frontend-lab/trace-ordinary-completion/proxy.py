"""One-field evidence-handoff prototype; not a product interface change."""
import argparse
import json
import subprocess
import sys

GUIDANCE = 'Trace the action from the control to the state change. State where the live state is owned and cite each callback, dispatch, or commit that carries the action there. For a local TS/TSX import, use follow_import to resolve the active implementation and cite the import and rule. Use one cited claim for each step so no link is implicit.'


def transform(raw, method, arm):
    if arm != 'candidate' or method != 'initialize':
        return raw
    reply = json.loads(raw)
    if 'error' in reply:
        return raw
    if 'instructions' in reply['result']:
        raise ValueError('upstream instructions changed; reconcile the frozen treatment')
    reply['result']['instructions'] = GUIDANCE
    return (json.dumps(reply, separators=(',', ':')) + '\n').encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('arm', choices=('released', 'candidate'))
    parser.add_argument('binary')
    parser.add_argument('arguments', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    # Same synchronous forwarding and framing in both arms. No retrieval mutation.
    with subprocess.Popen([args.binary, *args.arguments], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as child:
        for request in sys.stdin.buffer:
            message = json.loads(request)
            child.stdin.write(request)
            child.stdin.flush()
            if 'id' not in message:
                continue
            reply = child.stdout.readline()
            if not reply:
                raise ValueError('upstream exited before its response')
            sys.stdout.buffer.write(transform(reply, message.get('method'), args.arm))
            sys.stdout.buffer.flush()
        child.stdin.close()
        return child.wait(timeout=10)


if __name__ == '__main__':
    raise SystemExit(main())
