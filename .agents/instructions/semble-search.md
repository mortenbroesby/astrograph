# Find an implementation from behavior

From the intended checkout root, run upstream Semble against the local tree.

```sh
git rev-parse --show-toplevel HEAD
uvx --python 3.12 --from 'semble==0.8.0' semble search \
  'reject verification unless the checkout is clean and matches the requested revision' . \
  --top-k 3 --max-snippet-lines 8 --format text
```

The first run needs uv, the package and its public embedding model. Semble
builds a local index. The root `.sembleignore` excludes linked checkouts under
`.worktrees/`. Check the returned path and read the relevant lines before
using the symbol for a [JCodeMunch reference query](../skills/jcodemunch-routing/SKILL.md).
For unavailable tools or missing coverage, use targeted source inspection.
