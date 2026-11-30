# Evaluate the pinned Homebrew build

This local tap installs the historical 0.1.0 evaluation build. For the released 2.0.0 CLI, follow the [npm instructions](installation.md#npm-on-macos).

With Homebrew installed, create a local tap and copy the formula into it. Use
the folder printed by Homebrew. The formula fetches the upstream source
archive, checks its SHA-256 and builds with the committed Cargo lockfile.
Homebrew supplies Rust as a build dependency.

```sh
brew tap-new --no-git local/astrograph-evaluation
formula_dir="$(brew --repository local/astrograph-evaluation)/Formula"
mkdir -p "$formula_dir"
recipe="https://api.github.com/repos/mortenbroesby/astrograph/git/blobs/5d4d066002db1a8c00e9fa6ceb09b68ded89a5c2"
curl -fLsS -H 'Accept: application/vnd.github.raw+json' "$recipe" -o "$formula_dir/astrograph.rb" &&
  echo "f458f96be32c56bce690b44944253b8337c95ef308633ed36dda4f57bd824166  $formula_dir/astrograph.rb" | shasum -a 256 -c - &&
  brew install --build-from-source local/astrograph-evaluation/astrograph
astrograph --version
```

Register the installed binary with the checkout you want to search:

```sh
codex mcp add astrograph -- "$(brew --prefix local/astrograph-evaluation/astrograph)/bin/astrograph" serve --root "/absolute/path/to/frontend app"
```

The same registration arguments work with `copilot mcp add`. To remove the
evaluation install, run `brew uninstall local/astrograph-evaluation/astrograph`
and `brew untap local/astrograph-evaluation`.

To roll the evaluation tap back from a later packaging revision to `0.1.0`,
first repeat the download and checksum check above for the pinned formula.
Once the checksum passes, remove the installed Astrograph kegs with
`HOMEBREW_NO_AUTOREMOVE=1 brew uninstall --force local/astrograph-evaluation/astrograph`, then run
`brew install --build-from-source local/astrograph-evaluation/astrograph`.
Confirm that `brew list --versions local/astrograph-evaluation/astrograph`
lists only `0.1.0` and run `brew test local/astrograph-evaluation/astrograph`.
The registered MCP command uses the formula prefix and resolves the restored
executable there.

The [formula](../Formula/astrograph.rb) pins source revision
`bfa7ba78f66c4a3451226793af01acc57e2beea3`, which passed native stdio
verification in PR #244. The SHA-256 in the formula identifies the source archive.
The installation command above pins and verifies the formula file itself.

Homebrew lifecycle verification is an optional local check. Run
`python3 rust/tests/homebrew.py Formula/astrograph.rb` to reproduce it
on an Apple Silicon host with Homebrew and an empty Astrograph Cellar entry.
The check verifies exact source retrieval after installation, after reinstalling
the same version, and after upgrading to a test-only Homebrew packaging revision.
It uninstalls Astrograph and checks removal of the executable. Hosted Apple
Silicon covered the installed lifecycle. Intel macOS 13.7.8 with Homebrew 7.0.6
verified formula resolution and archive fetch. Full Intel installation remains
unverified. The benchmark owner received the installed-binary evidence for the
separate client-cost trials. A public tap and release channel require a distribution
decision. [Installed-binary handoff](https://github.com/mortenbroesby/astrograph/issues/237#issuecomment-7253881094)
