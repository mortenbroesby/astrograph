# Retained rmcp trial evidence

The [decision report](../../specs/architecture/rmcp-trial.md) records why Astrograph retained its native adapter. The [Intel measurements and client receipts](intel.json) and [native protocol observations](native-contract.json) remain available here.

To reproduce the comparison, create a detached worktree from the commit that integrated the trial and run the [original replay instructions](https://github.com/mortenbroesby/astrograph/blob/298bafdf44da971068f54406fe2b204b72a15a78/benchmarks/rmcp-trial/README.md) there.

```sh
git worktree add --detach ../astrograph-rmcp-replay 298bafdf44da971068f54406fe2b204b72a15a78
cd ../astrograph-rmcp-replay
```
