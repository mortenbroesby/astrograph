# Pinned declaration grammars

Build the checked-in parser and scanner source with Cargo. The declaration cache includes the digest of each parser's compiled inputs. A package version or lockfile change also changes the cache namespace.

| Parser | Upstream source | ABI | Crate archive SHA-256 |
| --- | --- | --- | --- |
| JavaScript 0.25.0 | [44c892e](https://github.com/tree-sitter/tree-sitter-javascript/tree/44c892e0be055ac465d5eeddae6d3e194424e7de) | 15 | `68204f2abc0627a90bdf06e605f5c470aa26fdcb2081ea553a04bdad756693f5` |
| TypeScript and TSX 0.23.2 | [f975a62](https://github.com/tree-sitter/tree-sitter-typescript/tree/f975a621f4e7f532fe322e13c4f79495e0a7b2e7) | 14 | `6c5f76ed8d947a75cc446d5fccd8b602ebf0cde64ccf2ffa434d873d7a575eff` |

Use Tree-sitter CLI 0.25.10 at `da6fe9beb4f7f67beb75914ca8e0d48ae48d6406`. Run each command in its parser directory, so the generator reads the same relative paths. For these packages, the patched flattened grammar JSON is the parser generator input.

```sh
(cd javascript && tree-sitter generate --abi 15 --output src src/grammar.json)
(cd typescript/typescript && tree-sitter generate --abi 14 --output src src/grammar.json)
(cd typescript/tsx && tree-sitter generate --abi 14 --output src src/grammar.json)
```

Run `shasum -a 256 -c SHA256SUMS` from this directory after generation. The manifest covers the generator inputs and outputs, scanners and upstream notices. Update it only with reviewed source changes. Preserve the upstream MIT notices in each package and the root notice shipped in native distributions.
