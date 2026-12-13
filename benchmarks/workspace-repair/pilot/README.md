# Ordinary workspace repair pilot

Can an agent follow a retargeted public export, fix fractional pricing and show why the direct consumer still works? The [ordinary prompt and executable controls](../README.md) stay fixed. The [design](../../../openspec/changes/compare-workspace-agent-repairs/design.md) permits one observation per setup. A complete valid roster qualifies even with zero successful repairs. A broken launch or missing required receipt stops subsequent slots. Neither outcome supports a claim of savings.

## Result on 13 December 2026

[The pilot stopped in the shell slot](result.json). The client recorded a first inference request but no completion, tool call, usage receipt or answer. Client elapsed time was 3.579 s after 1.974 s of staging. Token use and charges are unknown. The other three slots were withheld. There were no valid repairs to grade and no comparison of adoption, quality or cost.

The [published freeze](https://github.com/mortenbroesby/astrograph/commit/b9db42ac5f3f79a43a8665bad23b445f020c846b) correctly rejected a provider envelope that the credential-free loopback had never shown. The live request added MCP attribution with status `none`, the current checkout revision and dirty state, and metadata on six messages. All normalized fields common to the requests matched, including the full instructions, user prompt and tool offer. The configured permission profile and effective context matched too. The checkout metadata had appeared only on the second loopback request. The live client included it on the first.

Keep the [original decision](https://github.com/mortenbroesby/astrograph/pull/699). Before another roster, test a strict provider metadata check offline against this stopped launch and altered inputs. Reuse the [earlier transport checks](../../frontend-lab/trace-held-out-controls/qualification_transport.py) for turn identity and timestamps. Require the exact source, checkout, frame kinds and treatment-specific attribution. Reject unknown additions and changes to instructions, skills or tool schemas. The MCP arms still need their own attribution evidence. Keep product defaults unchanged.

## What counts as a grounded repair

Check the post-edit public route on 2.5 and all five quantities, the direct consumer on 2.5 and the changed files separately. Only the active implementation may change. The agent sees the disposable workspace, never the hidden checks. The grader runs a separate copy under a default-deny macOS sandbox with bounded time and output. It tests denial of private and sibling reads, writes and network access before running the edit.

The independent reviewer sees the answer and before and after sources under an opaque ID. Grade each of these five claims against the actual final bytes.

| Claim | Required support |
| --- | --- |
| Public import and call | `entry.js:1–2` |
| Live export | `packages/quote/package.json:6` |
| Returned calculation | The supporting lines in the edited `packages/quote/src/retargeted.js` |
| Direct import and call | `direct.js:1–2` |
| Unchanged calculation | `packages/quote/src/base.js:1` |

Accept equivalent line links, combined ranges, or a uniquely locatable exact quotation with a path. A precise calculation in the sole exported function suffices without its signature. Include any helper or branch needed to establish the result. A signature alone, an unlocated filename, a test result or source seen only in a tool trace cannot establish the calculation. Reject contradictions and stale claims presented as current. An accurate citation of nearest rounding can pass the source check and fail the behavior check. Record the grades before joining tool assignments.

## How to read the comparison

The [freeze](freeze.json) binds the reviewed inputs. The credential-free [offer probe](../agent-offers/README.md) exercises the actual tools with scripted calls. Its successful calls do not count as natural adoption. In the scored slots the ordinary prompt contains no tool instructions. The CLI executable is available on the assigned PATH. The MCP arms expose their respective tools through native Code Mode. The first request can therefore match across treatments even when the callable inventories differ.

Each client gets 100 seconds through exit. The 16,384-byte UTF-8 answer cap applies at grading. The 10,000-token tool truncation setting is a default. Neither limits the total charged tokens. Count all observed attempts and keep incomplete counters unknown. Distinguish client elapsed time from preparation, and report refresh only if a completed refresh was observed. Leave cost per grounded repair undefined for an unknown numerator or zero successes.

## Evidence lifecycle

Only the coordinating owner may dispatch this roster. The CLI subcommands in `pilot.py` separate credential-free preflight, private preparation, independent approval and public freeze from live dispatch. The first draft links the frozen commit and [#225](https://github.com/mortenbroesby/astrograph/issues/225). Retain its creation receipt before using the existing authenticated client. Preserve any interrupted reservation and withhold the remaining slots on invalid evidence. Never retry a consumed slot. Publish results on a descendant of the freeze.

Keep raw traces, answers, patches, grades and the private catalog on the review host. The following replay uses retained evidence only. It must work without network access, execution of patches, a writable directory or a client launch.

```sh
p=benchmarks/workspace-repair/pilot
r=target/replay-review
d="$r/workspace-agent-repair-pilot"
python3 -B "$p/pilot.py" replay --pilot "$d" --freeze "$p/freeze.json" \
  --publication "$d/publication.json"
python3 -B "$p/verify_stop.py"
python3 -B "$p/pilot.py" replay --pilot "$d-negative" --freeze "$p/freeze.json" \
  --publication "$d/publication.json"
```

The stop diagnostic pins both the native trace and the first request payload. It verifies the original rejection before accounting for each additional field. The last command must exit 1 with `reviewed grade disagrees with exact evidence`. The trusted multiline control keeps its passing behavior. Only its implementation citation changes to the signature line while the claimed passing verdict stays fixed.
