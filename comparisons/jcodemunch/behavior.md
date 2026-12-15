# How to interpret a result

[Developer guide](README.md) · [Per-tool descriptions](functionality.md) · [When results disagree](limitations.md)

Use these questions to read a result before making a claim. They describe the evidence a reader needs. They do not assert a hidden execution order. Published rules belong to the [pinned edition](sources.md). Case links point to observed outcomes.

## What was eligible?

Start with the selected root, revision and indexed population. Narrow that population to the requested path, language or declaration type. A file can be present without an extracted declaration. A declaration can be visible without a readable body. Check those boundaries independently.

In [S1](scenarios.md#s1) a deliberately excluded name and an invented name produced the same empty answer. In [N2](scenarios.md#n2) a Vue declaration was visible without a usable selected body. The next request depends on which boundary failed. Verify inclusion first, then try a file range if extraction failed.

## Why did this appear first?

| Question | Published selection rule | What can change the answer? |
| --- | --- | --- |
| Which definitions match my terms? | [C18](functionality.md#c18) uses lexical relevance by default. Optional similarity and graph signals change candidate selection or ordering. | Narrowing to a path removes namesakes. Lowering the result limit can merely hide them. |
| Which matches meet all constraints? | [C88](functionality.md#c88) intersects conditions. | A single incompatible operator or missing measurement can yield an empty intersection. Test each criterion alone. |
| Which definitions are prominent? | [C72](functionality.md#c72) can use direct incoming connections or recursively weighted importance. | A central dependency can rank highly even when another file contains the answer to a particular question. |
| Which source fits? | [C26](functionality.md#c26) starts from a selection. [C76](functionality.md#c76) starts from a query and packs ranked excerpts. | A signature may fit where the body does not. A highly ranked implementation can displace the line that proves its use. |

In [S2](scenarios.md#s2) a limit of one displayed the domestic definition. A path constraint selected the international one. Only the latter supplied a reason to exclude the domestic candidate for that request.

## What exactly does a relationship prove?

Consider a consumer that imports a function under a local name through a forwarding module.

1. **File dependency.** A resolved import identifies a supplier. It can import a different member or go unused.
2. **Binding.** The imported name, local alias and forwarded export must lead to the selected declaration. A matching word in a comment cannot complete this chain.
3. **Invocation.** A call site must use that binding. Passing the function as a value is a different use.
4. **Reachability.** A second caller can reach the target through the first. Preserve the intermediate step when explaining indirect impact.
5. **Execution.** Static reachability alone gives no execution count. Runtime evidence needs a mapped location, revision and collection window.

Compare [file consumers](functionality.md#c22), [references](functionality.md#c23), [calls](functionality.md#c48) and [runtime coverage](functionality.md#c07). [S3](scenarios.md#s3) shows why the first three can differ. The study did not import execution records.

## Which version does the answer describe?

A stored digest tests agreement with stored material. A current-source claim also needs the right checkout and current bytes. In [S5](scenarios.md#s5) an edit preserved file size and the timestamp was restored. The previous answer survived refresh. That observation leaves the underlying cause open.

For a comparison, check both endpoints before interpreting the difference. A switch of root, a move within one root and an edit at an unchanged path challenge different assumptions. A fresh lookup can recover successfully while a retained selection fails.

## How much of the answer was returned?

Separate three limits. **Coverage** describes what could be inspected. **Result limits** describe which matches were shown. **Excerpt limits** describe how much of a selected item was returned. Widening a result page cannot recover a file excluded from the scan. Reading the last line can answer a value question that more search hits cannot. See [S7](scenarios.md#s7) and [N4](scenarios.md#n4).
