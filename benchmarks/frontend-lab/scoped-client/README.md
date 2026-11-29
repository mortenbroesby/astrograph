# Does Codex choose the new lookup?

One fresh Codex CLI session per condition answered the frozen Canvas TV question on the complete exported Frontend Lab tree. All three supplied all four facts and cited exact source covering every required span. The strict scorer rejected the native answer because its first citation spanned ten lines. The other two answers met the eight-line limit. [Frozen labels](../questions.json)

| Condition in run order | Strict passes | Shell calls | Astrograph calls | Input (cached subset) | Output | Seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Native](native.json) | 0/1 | 7 | 0 | 225350 (205312) | 849 | 41.2 |
| [Available](available.json) | 1/1 | 7 | 0 | 214306 (196480) | 753 | 37.1 |
| [Directed](directed.json) | 1/1 | 0 | 15 including 3 failed | 170146 (146432) | 696 | 42.0 |

The unprompted agent chose shell reads. With explicit direction it obtained a correctly cited answer using Astrograph. The sanitized MCP records identify search_code and completion status. Which requests used occurrence mode and why three calls failed remain unknown. Input plus output per strict success was undefined for native, 215059 for available and 170842 for directed. Every condition had one attempt. The fixed order, different cache counts and unknown resolved model prevent attributing a cost difference to Astrograph. Earlier native repeats passed twice. [Native repeats](../native-repeat.md)

## Reproduction protocol

Use the existing full-corpus exporter, fresh read-only Codex command and external scorer in [full_corpus.py](../../full_corpus.py). The pinned tree is 48cf57078af22a87803f92059ccc4e4478211380. Keep the oracle outside the client checkout. The native invocation is the documented Canvas TV baseline. For available and directed runs use the same command with the following additional argument after exec, replacing BINARY and ROOT with absolute paths:

```sh
-c 'mcp_servers.astrograph={command="BINARY",args=["serve","--root","ROOT"],required=true,enabled_tools=["search_code","read_selected"],disabled_tools=[]}'
```

Use the ordinary question unchanged for available. Append “Use Astrograph search_code for discovery and its occurrences mode to inspect matching sites in discovered files before answering.” for directed. Count each completed command_execution event as one shell call and each completed mcp_tool_call event by server, tool and status. Keep only the sanitized record. Both assisted trials used the same intermediate development binary, identified by SHA-256 in each record. The final release needs its own repeated, order-balanced pre/post-edit trials under #225.
