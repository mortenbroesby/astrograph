# How Astrograph works

<img src="assets/how-it-works.png" width="600" alt="An agent finds settleOrder by inspecting text matches or by asking Astrograph for matching declarations. Both routes end at the source.">

**Where is `settleOrder` defined?** Suppose the name appears in a TypeScript function, its callers and its tests.

- **Before Astrograph**, your agent searches the checkout for the text `settleOrder`, opens matching files and distinguishes the definition from calls. It reads the definition and cites the file and lines.
- **With Astrograph**, your agent asks a local server for declarations named `settleOrder`. If two files define it, the agent picks the relevant path, reads that definition and cites its lines.

The agent calls Astrograph through the Model Context Protocol (MCP). If a file changes before the agent opens a saved selection, Astrograph can mark the selection stale so the agent knows to look again.

[Connect your agent](installation.md) · [See the search and source-reading examples](retrieval.md)

<details>
<summary>View the Mermaid diagram</summary>

```mermaid
flowchart LR
    accTitle: Where is settleOrder defined?
    accDescr: Before Astrograph, the agent checks text matches to find the definition. With Astrograph, the agent asks for definitions by name and chooses a matching path. In both cases the agent reads the source and cites its lines.
    subgraph before["Before"]
        direction TB
        B1["Search for<br/>settleOrder"]
        B2["Open files and<br/>check each match"]
        B3["Read definition<br/>and cite lines"]
        B1 --> B2 --> B3
    end
    subgraph after["With Astrograph"]
        direction TB
        A1["Ask local server<br/>for settleOrder"]
        A2["Choose among<br/>matching definitions"]
        A3["Read definition<br/>and cite lines"]
        A1 --> A2 --> A3
    end
    before ~~~ after
```

</details>
