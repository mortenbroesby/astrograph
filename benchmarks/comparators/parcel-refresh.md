# Does the excerpt match the edited checkout?

A developer wants the exact body of `Envelope.MeasureParcel` in `Parcel.ts`
after a same-size edit. The question is whether each discovery and read
returns the current method, even if the file timestamp is restored.
A second method with the same name makes a name-only check unsafe.

## Run the offline check

From the repository root run `python3 -B -m doctest -v benchmarks/comparators/parcel-refresh.md`.
This tests the labels and grading rule with original examples. It makes no
product calls. To repeat the observation follow the separate sequence below.

Use the [original Astrograph Parcel fixture](../../openspec/changes/archive/2026-12-15-consolidate-tree-sitter-analysis/comparison.md)
from #746, in the section “Exact inputs for the paired Parcel measurements”.
The four files are repository-authored examples under the project license.
Write UTF-8 with CRLF including the final newline. Here only the TypeScript
literal changes. Lines are one-based inclusive and byte ends are exclusive.

```pycon
>>> from pathlib import Path
>>> from hashlib import sha256
>>> record = Path("openspec/changes/archive/2026-12-15-consolidate-tree-sitter-analysis/comparison.md")
>>> section = record.read_text(encoding="utf-8").split("Exact inputs for the paired Parcel measurements", 1)[1]
>>> files = {name: section.split("\n" + name + "\n\n```text\n", 1)[1].split("```", 1)[0].replace("\n", "\r\n").encode() for name in ("Parcel.ts", "Parcel.cs", "parcel.rs", "parcel.zig")}
>>> before = files["Parcel.ts"]
>>> after = before.replace('"blå"'.encode(), '"grå"'.encode())
>>> len(before) == len(after) == 163
True
>>> sha256(before).hexdigest()
'a983b8bc453fa4ee23563062eb62939226907c628540720c027175b5efa24ca2'
>>> sha256(after).hexdigest()
'cd1dd1efd0cf112a4a4224671978b8f649a465afa5ae384bf0b1f4ddd6f904f6'
>>> body = 'MeasureParcel(): string {\r\n    return "grå";\r\n  }'.encode()
>>> after[37:87] == body and before[109:158] == after[109:158]
True

```

Bind the reply to its request and checkout **outside** the tool. Obtain
the owner from the qualified identity or the independently labelled range
in the checked file. Require exactly one target. For a line-only response
check lines and full text, without claiming the tool returned byte offsets.
For an offset-bearing response also require `[37,87)`. Compare decoded JSON
strings re-encoded as UTF-8 without newline conversion.

```pycon
>>> def current(source, *, checkout, path, owner, lines, excerpt):
...     return (checkout == "active" and path == "Parcel.ts" and owner == "Envelope"
...             and lines == (3, 5) and excerpt == source[37:87])
>>> hit = dict(checkout="active", path="Parcel.ts", owner="Envelope", lines=(3, 5), excerpt=body)
>>> current(after, **hit)
True
>>> current(before, **dict(hit, excerpt=before[37:87]))
True
>>> wrong = [dict(checkout="sibling"), dict(path="Other.ts"), dict(owner="Crate"),
...          dict(lines=(4, 5)), dict(lines=(3, 6)), dict(excerpt=before[37:87]),
...          dict(excerpt=after[109:158]), dict(excerpt=body[1:]),
...          dict(excerpt=body.replace(b"\r\n", b"\n")), dict(excerpt=None)]
>>> [change for change in wrong if current(after, **(hit | change))]
[]

```

## Repeat the observation

Use two new Git checkouts per condition. In each, commit the four files
above once. Give the processes a fresh home, separate empty `CODE_INDEX_PATH`
and `ASTROGRAPH_CACHE_DIR`, set `JCODEMUNCH_SHARE_SAVINGS=0` and
`JCODEMUNCH_TOKENIZER_DOWNLOAD=0`, and deny network access. Preserve private
requests, replies, process order, errors and file timestamps. Stop grading
if input hashes, clock conditions or request bindings cannot be established.

1. With installed Astrograph 2.4.0 (tree of `f81293c85d25a16eed44bc18633ae9b6ed62144c`),
   run `astrograph prepare-index`, `astrograph search MeasureParcel --mode declarations`
   and `astrograph find-declaration Parcel.ts MeasureParcel`, each with
   `--root` pointing to this checkout. Expect an ambiguous lookup including
   Crate on lines 8–10. Check the Envelope hit in each read.
2. Start installed `jcodemunch-mcp serve` 1.108.501 over stdio. Initialize,
   list tools and use the advertised `order` actions with JSON output.
   Run `index_folder` on this checkout with local identity, AI summaries off
   and incremental mode omitted. Allow state changes only for indexing.
   Use the returned repo for `search_symbols` with query `MeasureParcel`
   and five results maximum. Pass the unique Parcel.ts line 3 ID to
   `get_symbol_source` with verification on. Check the qualified method,
   lines and bytes. Repeat this search/read pair at each stage.
3. Save the original stat, write `after` to Parcel.ts and check equal size.
   In one condition require a changed mtime. In the other restore it with
   `os.utime(path, ns=(old.st_atime_ns, old.st_mtime_ns))` and verify equality
   in nanoseconds. Leave the edit uncommitted. Read immediately without a
   deliberate wait, repeat the default index and read, then restart the
   server with the same cache and read again.
4. Repeat both Astrograph reads, prepare again and repeat search.
   Finally rerun the comparator index with `incremental=false` and read.
   Check the edited file still has the expected bytes.

## Results and decision

Two fresh completed runs per condition on macOS, 15 December 2026.
Counts are current excerpts over attempts for jCodeMunch 1.108.501.
These runs repeat the exploratory pilot separately. An earlier recorder
exhausted its output counter and supplied no complete run.

| Stage in order | Changed mtime | Restored mtime |
| --- | --- | --- |
| Original after indexing | 2/2 | 2/2 |
| Immediately after edit | 0/2 | 0/2 |
| Default incremental index | 2/2 | 0/2 |
| Restart after that index | 2/2 | 0/2 |
| Full rebuild | 2/2 | 2/2 |

**Observation.** All eight misses returned the original method with content
verification true. The immediate changed-time reads flagged an uncommitted
edit. The restored-time misses reported fresh. The [published indexing
description](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md#L901-L910)
motivates the timestamp control. The experiment cannot establish the
internal cause, restart alone, delayed refresh or behavior in other releases.

**Developer action.** The first correct edited comparator answer followed
default indexing with changed time and a full rebuild with restored time.
Count all preceding calls when evaluating recovery. Astrograph returned
the exact Envelope span in 8/8 original and 12/12 edited reads. Ambiguity
still required selecting the correct owner.

**Recommendation.** Retain Astrograph's live source verification. Reopen
the decision if the active checkout yields stale bytes or a wrong owner.
This directed check establishes neither relative speed nor agent success
or cost. Use the [comparison checklist](../../specs/implementation/benchmarks.md#when-is-a-behavior-verified)
before extending the claim.
