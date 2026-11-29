# macOS portable token replay

The tiny-unit-price capture ran on Intel macOS with Codex 0.162.1. Two offline replays of the retained trial produced identical portable objects and matched the capture. The public record preserves counts and provenance. Its private inference payloads are excluded from version control. Reproduce the accounting using the fixture and capture commands in the [benchmark guide](../../README.md). A new live run can produce a different trajectory and cache usage.

The final run passed the pinned scorer with 68,201 provider tokens and 19.415478 seconds of model command time. The provider input included 65,792 cached tokens. Two model tool calls delivered 29 and 58 visible result tokens. The three tool namespace definitions measured 9,465 tokens in the documented canonical JSON representation. Hidden context, provider framing and server-retained input prevent a complete portable total.

Development runs were also recorded. An isolated client exited 1 after about 1.1 seconds with no observed usage. A successful host native launcher control used 68,184 provider tokens in 20.085010 seconds of model command time. A preliminary capture with the new CLI passed at 68,190 provider tokens with two tool rounds. The separate directed Zustand trial retained a failed search followed by a successful bounded read. Its independent reference counts and outcomes are on [issue #225](https://github.com/mortenbroesby/astrograph/issues/225#issuecomment-7254315652). These development observations use different measurement boundaries and do not form a paired performance comparison.

During an independent review on the capture host, the controller can prepare an ignored `target/replay-review/portable-inputs.json` with the absolute paths of the pinned Python interpreter, the graded private trace and the private fallback trace. Use its interpreter directly with `-B benchmarks/visible_tokens.py replay TRACE`. Compare two outputs byte-for-byte and compare the graded portable object with this directory's JSON. For fallback, independently encode the inference response tool arguments and ensuing request result parts, matching call IDs. Confirm the designated private sentinel occurs in the fallback source and is absent from both replays, stderr and every published artifact. Never publish this local inventory or the retained private inputs. On another host, generate a fresh capture and use the pinned public fixture for exact expected counts.

Prepare the vocabulary on the writable capture host before the reviewer starts. Set `SOURCE_VOCABULARY` to an existing `o200k_base.tiktoken` file and `REVIEW_CACHE` to a new private directory outside the checkout. This copies only after checking the pinned digest; do not rely on the default temporary-directory cache. Add the resulting absolute `REVIEW_CACHE` path as `TIKTOKEN_CACHE_DIR` in the private inventory.

```sh
mkdir -m 700 "$REVIEW_CACHE"
python3 -B - "$SOURCE_VOCABULARY" "$REVIEW_CACHE" <<'PYCODE'
import hashlib, pathlib, sys
source, cache = map(pathlib.Path, sys.argv[1:])
raw = source.read_bytes()
assert hashlib.sha256(raw).hexdigest() == "446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d"
url = "https://openaipublic.blob.core.windows.net/encodings/o200k_base.tiktoken"
(cache / hashlib.sha1(url.encode()).hexdigest()).write_bytes(raw)
PYCODE
```

A direct offline replay from the worktree root, using the absolute paths supplied by the controller, is:

```sh
TIKTOKEN_CACHE_DIR="$REVIEW_CACHE" /absolute/path/to/python -B benchmarks/visible_tokens.py replay /absolute/path/to/private-trace
```

A read-only reviewer needs an explicit vocabulary cache. The default tiktoken cache calls Python's writable temporary-directory probe, even with the library already installed. On the capture host, put the pinned o200k_base asset in a dedicated `TIKTOKEN_CACHE_DIR` before review. The tiktoken 0.14.0 vocabulary SHA-256 is `446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d`. Include the cache directory in the private inventory. From the worktree root, this command needs only read access and works with networking disabled.

```sh
python3 -B - <<'PY'
import hashlib, json, os, pathlib, subprocess

inventory = json.loads(pathlib.Path("target/replay-review/portable-inputs.json").read_bytes())
cache = pathlib.Path(inventory["TIKTOKEN_CACHE_DIR"])
url = "https://openaipublic.blob.core.windows.net/encodings/o200k_base.tiktoken"
asset = cache / hashlib.sha1(url.encode()).hexdigest()
assert hashlib.sha256(asset.read_bytes()).hexdigest() == "446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d"
env = dict(os.environ, TIKTOKEN_CACHE_DIR=str(cache))
for key in ("graded_trace", "fallback_trace"):
    cmd = [inventory["python"], "-B", "benchmarks/visible_tokens.py", "replay", inventory[key]]
    a, b = (subprocess.run(cmd, env=env, capture_output=True, check=True) for _ in range(2))
    assert a.stdout == b.stdout
    assert all(inventory["sentinel"].encode() not in stream for stream in (a.stdout, a.stderr, b.stderr))
    portable = json.loads(a.stdout)["portable"]
    if key == "graded_trace":
        record = pathlib.Path("benchmarks/runs/visible-token-replay/tiny-unit-price.json")
        assert portable == json.loads(record.read_bytes())["portable"]
    else:
        assert [c["argument_tokens"] for c in portable["calls"]] == [52, 50]
        assert [c["deliveries"][0]["part_tokens"] for c in portable["calls"]] == [[13, 34], [13, 66]]
    print(key, "reproduced")
PY
```

A later cache rehearsal validated a fresh copy of the pinned vocabulary and replayed the graded trace with Python temporary-directory probing and socket creation denied in the replay process. The uncached variant failed with the generic tokenizer diagnostic. This process-level simulation does not enforce a filesystem-wide write or network denial: `sandbox-exec` itself failed with `sandbox_apply: Operation not permitted` in that restricted session. A controller must repeat the direct command under its actual no-write, no-network sandbox for this candidate.

The check above was reproduced on Intel macOS under a sandbox denying filesystem writes and networking. In a separate default capture (tiny-unit-price trial 3), the controller monitored an initially empty dedicated temporary directory, observed the trace file during execution and confirmed its removal after exit. The real client passed with 68,106 provider tokens, 20.325433 seconds of model command time and zero stderr bytes. The pinned lifecycle regression exercises the same CLI with a fixture Codex executable for a successful default run, malformed trace and opt-in retained replay. Use the writable capture host for lifecycle tests. A read-only reviewer can check the graded and fallback evidence with the command above and inspect the saved issue response in `target/replay-review/portable-issue-225.json` against the linked comment.
