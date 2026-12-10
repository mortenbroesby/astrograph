# How Astrograph works

<img src="assets/how-it-works.png" width="600" alt="An agent finds settleOrder by inspecting text matches or by asking Astrograph for matching declarations. Both routes end at the source.">

## What is a symbol?

A **symbol** is a named part of a program, such as a function, class or variable. In the diagram, the symbol is a TypeScript function named `settleOrder`.

```ts
export function settleOrder(order: Order) { /* … */ } // declares the function
await settleOrder(order);                             // calls it
```

A text search finds both lines, plus any tests that mention the name. Asking Astrograph for declarations narrows the results to places that introduce that name. If two files define a function called `settleOrder`, the agent uses their paths to choose which one to read.

## Where can that save tokens?

Tokens are the chunks of text the model processes. Astrograph searches the checkout locally. Only the returned search results and source excerpts enter the conversation from that lookup. In the example, the agent can choose the relevant declaration and read `src/orders.ts:12–18`. The rest of the file, the callers and the tests can stay out of the conversation.

The saving depends on what the agent would otherwise read. If a plain text search already returns just the needed lines, the extra lookup can cost more tokens. If the question is how callers use the function, those callers are worth reading too.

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
