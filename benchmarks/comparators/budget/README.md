# Comparator evidence budget replay

Run from the repository root with Python 3.12 or later, `tiktoken==0.14.0`, and the cached `o200k_base` vocabulary (SHA-256 `446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d`):

```sh
python -B -m benchmarks.comparators.budget.curve > results.json
python -B -m unittest discover -s tests -p 'test_comparator_budget.py'
```

The frozen protocol specifies hashes, ordered components and cutoffs. The retained [results](results.json) show every event, component cost, cumulative cost, first delivery, duplicate evidence, misses and errors. The original replay validates the complete roster and each source span before attribution. Each component is encoded independently, and a budget admits only the longest prefix of complete events. A failed or unavailable operation is retained; unobserved content has no imputed cost.

| Capture | Tool / task | Facts at 512 | 2,048 | 8,192 | Unlimited |
| --- | --- | ---: | ---: | ---: | ---: |
| Both | rg / development | 0/1 | 1/1 | 1/1 | 1/1 |
| Both | rg / held-out | 4/4 | 4/4 | 4/4 | 4/4 |
| First | SigMap / development | 0/1 | 0/1 | 0/1 | 0/1 |
| First | SigMap / held-out | 0/4 | 0/4 | 0/4 | 0/4 |
| Later | SigMap / development | 0/1 | 0/1 | 1/1 | 1/1 |
| Later | SigMap / held-out | 0/4 | 0/4 | 4/4 | 4/4 |

The developer can locate the first complete response establishing each fact: in the later capture the held-out SigMap expansion first delivers all four at 2,644 tokens; its next source read repeats all four for 97 more tokens. The development expansion misses the declaration; the subsequent source read establishes it at 5,121 cumulative tokens. That fallback remains necessary in this recorded workflow. The initial SigMap attempts failed during setup and cannot establish any facts. Two offline runs on the frozen inputs produced identical output.

These are portable content counts from retained artifacts, not a model transcript, provider usage or a grounded answer measurement. Arguments, wrappers and unobserved output are excluded; each captured component is encoded separately. The original captures were not a controlled speed comparison. The initial SigMap setup failures have no captured payloads. Their empty prefixes have zero delivered content tokens and the cost of the failed setup is unknown. All eight rows leave grounded answer success and monetary cost unknown.
