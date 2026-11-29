# Held-out frontend refactor question

Pinned corpus: Everyday Assistants `0780dc2d357f7c09751db156f3fdbbc922b42edb`. No prior recorded trial used this question. The author inspected the source to freeze the rubric before launching a client.

> We want to reuse the product thumbnail UI in another assistant. What would you move into a shared component, and what should stay with Nemlig? Trace how an image reaches the picker today and suggest one regression check before the move. Answer concisely with repository-relative file:line citations. Use only local repository source and product documentation; do not consult agent instructions, skills, hooks, plugins, host files, network services, or other repositories.

## Independent scoring

Award one architecture point and one citation point separately for each dimension. Each citation point requires a valid repository-relative path and accurate line or span supporting the corresponding observation. Equivalent evidence and defensible alternatives are admissible. A grounded pass requires all four points in each category and no material contradiction. An answer may defer extraction until there is a second caller.

1. Trace the real picker path for complete products. Credit two connected steps connecting validated image data to the visual component. The picker builds a map for displayed, complete views (`apps/nemlig-assistant/src/picker/product-viewer.tsx:1793-1818`); the page looks up a thumbnail, including a product-ID fallback (`picker/viewer-page.tsx:852-863` and e.g. `:988`); the complete summary passes a thumbnail or a validated view URL into the visual (`picker/components/product.tsx:285-307`). Below, shorter paths are relative to `apps/nemlig-assistant/src/`.
2. State a reusable rendering boundary. For example, pass an already-approved optional URL and alt text to a small component; preserve the placeholder for absent or failed images and the displayed accessibility behavior. `picker/components/product.tsx:232-262,300-307`. Keep provider lookup outside the generic renderer.
3. Keep the provider trust policy with Nemlig: accept HTTPS URLs with an explicitly allowed origin, omit malformed or disallowed URLs, and preserve filtering even after extraction. Representative evidence: `product-presentation.ts:4-23,129`, `picker/product-viewer.tsx:1801-1808`, and the defense on the non-thumbnail path in `picker/components/product.tsx:300-305`.
4. Name a specific regression case, input and observable expectation that enforces this boundary. Examples include an untrusted image host being omitted (`product-presentation.test.ts:138-144`) or a load failure moving the UI to its fallback (`picker/components/product.tsx:243-260`). Do not require all possible tests or claim that a proposed test already exists.

## Conditions

Use two native and two Astrograph-available fresh Codex CLI sessions, ordered native / available / available / native, run sequentially. Pin model and effort, source revision, client version, binary and prompt. Only the available sessions receive the read-only MCP server. The prompt contains no tool hint. If no available session uses Astrograph, add two runs with the same question and a separately labeled, session-scoped instruction: “For repository source exploration, start with the configured local Astrograph search_code tool. Use native read tools to inspect or verify additional context as needed.” Keep the benchmark question itself unchanged. Give the anonymized answers and frozen rubric to a fresh independent scorer.

Record completed and failed tool calls, elapsed time, and separate native input, cached-input and output counters. Compare efficiency only among fully passing answers. Small samples, provider caching and fixed schedule limit inference.
