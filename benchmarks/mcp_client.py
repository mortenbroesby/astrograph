"""Standard MCP handshake for the repository's stdio clients."""
import json


INITIALIZE = json.dumps({
    "jsonrpc": "2.0", "id": "init", "method": "initialize",
    "params": {"protocolVersion": "2025-06-18", "capabilities": {},
               "clientInfo": {"name": "astrograph-check", "version": "1"}},
}) + "\n"
INITIALIZED = '{"jsonrpc":"2.0","method":"notifications/initialized"}\n'


def check_init(line):
    reply = json.loads(line)
    if (not isinstance(reply, dict) or reply.get("id") != "init"
            or reply.get("result", {}).get("protocolVersion") != "2025-06-18"):
        raise ValueError(f"Unexpected initialize response: {reply}")


def initialize(process, read_line=None):
    def send(message):
        process.stdin.write(message if process.text_mode else message.encode())
        process.stdin.flush()

    send(INITIALIZE)
    check_init(read_line() if read_line else process.stdout.readline())
    send(INITIALIZED)


def batch_requests(requests):
    return INITIALIZE + INITIALIZED + "".join(json.dumps(row) + "\n" for row in requests)


def batch_replies(output):
    first, *rest = output.splitlines()
    check_init(first)
    return [json.loads(line) for line in rest]
