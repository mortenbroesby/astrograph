# Can ordinary Codex continue from a control to its active source?

**Qualification stopped.** All four sessions finished. Both Bass answers cited the complete chain, including the active import. Both Restart answers described the visible outcome but missed the hook return that exposes the command to the component. Three sessions selected Astrograph first. Across all four, zero later provider-issued calls matched a continuation delivered by an earlier result and supplied the required cited connection. Keep the prototype opt-in. The evidence supports neither a held-out qualification nor a cost comparison. [Frozen decision rules](qualification-freeze.json) · [Graded observations](observations.json)

| Control | First tool | Astrograph / shell calls | Complete cited chain | What happened |
| --- | --- | --- | --- | --- |
| Bass, original | Astrograph search | 4 / 4 | Yes | Codex requested 20 occurrences. The tool rejected that request with MCP error -32602 because the maximum is 10. Codex used shell and also resolved the active import through Astrograph. |
| Bass, edited | Astrograph search | 2 / 2 | Yes | Codex found the retargeted helper. Its import lookup supplied exact source, but did not match a previously delivered continuation. |
| Restart, original | Shell | 0 / 3 | No | The answer omitted the active hook import, invocation and return. |
| Restart, edited | Astrograph search | 2 / 2 | No | The filtered search returned zero hits. Codex changed the query instead of taking the offered retry. Its answer omitted the hook return. |

The opt-in prototype offers concrete follow-up calls in MCP search results. The [offline replay](results.md) reached the active import and destination from all four historical first queries. Explicitly manual queries recovered all 22 labeled facts in both arms. These observations explain what was available to the sessions. The four live answers determine qualification. Ordinary use can mix sources, so unique attribution remains unknown.

## Verify the result

The [prospective freeze](qualification-freeze.json) binds the four plans, ordinary questions, binary, source labels, offered tool definitions and grading. The independent reviewer accepted freeze `93ba170ab07776d714026803e764cd8ba6234e5727e07730a51b73adbb2c1733` on commit `6db2c883` before dispatch. Each slot had one reservation. [Capture inventory](capture-receipts.json) binds the four retained sessions and the acceptance record. Blind grades were bound to shuffled answer bytes and the source manifest before joining them to tool histories.

For the private replay paths, read `target/replay-review/inputs.json` in the implementation worktree. The private archive contains the roster, staged corpus, prototype, captures and grades. It excludes client configuration and credentials. Its SHA-256 is `c75398c01b0fef741da6df01049b7cc8cf7c2d87f0845369bf9477217f231019`. Raw traces and answers stay private.

Run from the repository root with PRIVATE and DECODER taken from that input file. The decoder revision is pinned by the scorer.

```sh
python3 -B benchmarks/frontend-lab/control-source-continuation/qualification.py verify "$PRIVATE"
python3 -B benchmarks/frontend-lab/control-source-continuation/test_transport.py -v
python3 -B benchmarks/frontend-lab/control-source-continuation/score.py score "$PRIVATE" --decoder "$DECODER" > /tmp/control-source-score.json
cmp /tmp/control-source-score.json benchmarks/frontend-lab/control-source-continuation/observations.json
```

The scorer checks the terminal answers, blinded grades, first requests, provider-issued calls, native terminal receipts and delivered output. It credits a suggestion only after its issuing result reached a provider request, and only if a later call used its name and arguments. A delivered source span must match current fixture bytes and support a cited material fact. [Chronology controls](test_transport.py)

## Boundary fixes after the trial

Two public stdio regression tests failed against the trial binary. At an exact 443-byte response budget, the omission notice displaced the only source hit. A 513-character checkout-relative path produced a suggested call that the destination tool rejected.

The corrected build drops optional metadata before dropping source and checks generated paths and import names against the adapter’s 512-character limit. All six [stdio tests](../../../tests/test_control_source_continuation.py) passed, including exact budget boundaries and 512/513-character arguments. Scripted replay still reached the active import in all four cases. The live results above apply to the frozen trial binary. The corrected build has had no further ordinary-Codex trial.

## Active hook return follow-up

The opt-in result now links the Restart receiver to its caller binding, import and active returned object. Scripted public-interface replay verified the exact connection on both known checkouts. [Restart results](hook-evidence.md)

The [handler-limit follow-up](limit-recovery.md) records four observed recoveries and the citation gaps that persisted after successful retrieval.
