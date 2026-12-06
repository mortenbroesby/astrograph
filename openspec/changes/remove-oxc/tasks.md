## 1. Use one syntax stack across navigation and retrieval

- [x] 1.1 Ship the registered Tree-sitter declaration extractor and verify the grammar cutover. [Declaration implementation](https://github.com/mortenbroesby/astrograph/pull/543) · [Cutover verification](https://github.com/mortenbroesby/astrograph/pull/549)
- [x] 1.2 Move declaration filename and cache classification to Astrograph. Verify exact CLI and MCP results, warm and cold cache, and current linked-checkout source. [Merged delivery and independent verification](https://github.com/mortenbroesby/astrograph/pull/554) · [Hosted evidence](https://github.com/mortenbroesby/astrograph/actions/runs/47708894981)
- [ ] 1.3 Move comment-aware lexical evidence selection to the registered grammars and verify bounded exact excerpts and malformed-source fallback. [Frozen original CLI and MCP source cases](lexical-cases.json)
- [ ] 1.4 Move named local imports and exports. Verify identity at a use site, including both known shadowing and unrelated-property regressions, ambiguity and post-edit retargeting.
- [ ] 1.5 Move verified returned members, references, call hierarchy, paths and impact. Verify that a reassigned binding can still be a reference while its original callable destination is no longer proven.
- [ ] 1.6 Remove remaining Oxc dependencies and transition code. Check the locked release graph and replay the installed tools on the merged build.
