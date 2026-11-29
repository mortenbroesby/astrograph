# Grounded answers and scoped abstention

This provider-free control suite asks the same new question about a Zustand subscription on two verified views of the public Git tree. One view shows every requested detail. The other establishes initialization and delegation but omits the underlying removal implementation. A response to that view must explain the supported details and identify the remaining uncertainty. The original independently authored bytes are in cases/oracle.json. See the [Zustand MIT license](../../comparators/ZUSTAND-LICENSE).

Run from the repository root with Python 3.11 or later.

```sh
python3 -B benchmarks/zustand-heldout/abstention/replay.py replay
python3 -B -m unittest discover -s tests -p test_scoped_abstention.py
python3 -B benchmarks/zustand-heldout/abstention/replay.py toy
```

| Directed synthetic controls | Successes | Scheduled | Supported facts with cited evidence |
| --- | ---: | ---: | ---: |
| Sufficient source, full grounded answer | 2 | 4 | 8/12 |
| Restricted source, appropriate scoped abstention | 1 | 4 | 6/8 |

The exact and alternative full citations passed. On restricted evidence the answer that supported both visible facts and withheld only the remaining one passed. A wrong-source full answer, a malformed response, an unsupported assertion, an out-of-view citation and a blanket refusal failed. The report retains each row's supported and missing facts, abstentions and rejection reasons. It also counts facts explicitly withheld; an answer can withhold an unavailable fact while still failing for omitting supported content. Task success requires both conditions. Provider tokens, elapsed time and any agent cost per success remain unknown. These rates describe synthetic controls designed to exercise grading. No agent answered these questions.

## Reproduce and inspect the evidence

The independent labeler sealed a one-question pack before implementation. A different reviewer checked the exact Git blobs, byte offsets, citation alternatives and allowlists. The pre-release grader commit `273f23f8` includes only unrelated toy examples and the frozen eight-slot roster. The held-out pack and source objects were released at `3d2ce584`. The grader authenticates those bytes against freeze.json and the pinned Git tree, then binds each independent semantic judgment to the SHA-256 of the exact answer. Citations may cover anchors using enclosing or split inclusive line ranges. Extra claims still require a semantic judgment and supporting source.

The blind packet for each opaque ID contains its prompt, original answer, digest and only the permitted source bytes. Give the reviewer the appropriate ID directories and access to the grading rubric separately; keep the roster-to-view mapping outside these inputs. For any future agent evaluation, isolate each agent from other IDs, Git metadata and grader artifacts. These replay inputs are not a runtime security sandbox.

```sh
python3 -B benchmarks/zustand-heldout/abstention/replay.py blind /path/to/new-private-directory
python3 -B benchmarks/zustand-heldout/abstention/replay.py check-blind /path/to/new-private-directory
git clone --bare https://github.com/pmndrs/zustand.git zustand.git
python3 -B benchmarks/zustand-heldout/abstention/replay.py source-objects zustand.git rebuilt-objects.json
cmp rebuilt-objects.json benchmarks/zustand-heldout/abstention/cases/source-objects.json
```

After the release, two fault injections exposed weaknesses in input validation. A coordinated deletion from the input schedule and answer list was accepted by the loader, and a POSIX named pipe escaped the blind-directory membership check. The corrected loader checks the pre-release schedule digest and rejects special entries. Both failure cases are covered in the tests. These changes preserve the label bytes and per-claim scoring rules. The independent semantic reviewer saw only opaque answer bundles with their assigned source bytes and the original grading rubric.
