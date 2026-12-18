# Direct CLI parser guard

Run from the repository root with npm.

```sh
npm exec --yes --package=@ast-grep/cli@0.51.4 -- sh engineering/ast-grep/check.sh
```

With ast-grep 0.51.4 already on PATH, run `sh engineering/ast-grep/check.sh` offline.

The PR workflow uses the same command for adapter, tooling and workflow changes.
Fixtures cover both handwritten parsers removed during [#484](https://github.com/mortenbroesby/astrograph/pull/484) and [#486](https://github.com/mortenbroesby/astrograph/pull/486).
The scan also checks inline exceptions because the fixture runner ignores suppression comments.
Explain any intentional exception and put `// ast-grep-ignore: RULE-ID` immediately before the line.

The rules check syntax in `src/direct_cli.rs`. They match `args.next()` and `starts_with` with a quoted literal beginning with `-` when the nearest function takes `args: &[OsString]`.
Renamed parameters or iterators, aliases, raw or escaped literals, macros and delegated parsing can evade detection.
Unrelated checks inside a matching function can need a reviewed exception.

## Historical replay

In a checkout containing both commits, run each rule separately. Findings exit nonzero.

```sh
for rev in 40fae9d66d6e3a6cf3649d44385e598af7696dc6 3f85626d5f74c2cd38d88cf8959709a4b0240564; do
  for rule in engineering/ast-grep/rules/*.yml; do
    git show "${rev}:src/direct_cli.rs" | ast-grep scan --stdin --rule "$rule"
  done
done
```

Using ast-grep 0.51.4, the iterator rule reports two findings in each revision. The prefix rule reports one and two, respectively. The cached binary can be used directly for this replay.
