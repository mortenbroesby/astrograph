# How Astrograph works

Suppose you ask your coding agent, “Where is `settleOrder` defined?” The name appears in a TypeScript function, its callers and its tests. Both routes below start with the same local checkout and end with a citation you can open.

```mermaid
flowchart LR
    accTitle: Finding a function before and after connecting Astrograph
    accDescr: Without Astrograph the agent searches for text and checks the matching files. With Astrograph the agent requests a declaration by name and reads its source before citing it.
    subgraph before["Before · File tools"]
        direction TB
        B1["Agent searches for<br/>settleOrder as text"]
        B2["Opens matches to tell<br/>calls from definitions"]
        B3["Reads the definition<br/>and cites its lines"]
        B1 --> B2 --> B3
    end
    subgraph after["After · Astrograph"]
        direction TB
        A1["Agent asks the local server<br/>for a named declaration"]
        A2["Server searches the checkout<br/>and returns matching locations"]
        A3["Agent reads the selected source<br/>and cites its lines"]
        A1 --> A2 --> A3
    end
    before ~~~ after
```

Astrograph runs as a local tool your agent calls through the Model Context Protocol (MCP). If two files define `settleOrder`, the agent can use their paths to choose which definition to read. If you edit the file before it opens a saved selection, Astrograph can mark that selection stale so the agent knows to look again.

[Connect your agent](installation.md) · [See the search and source-reading examples](retrieval.md)
