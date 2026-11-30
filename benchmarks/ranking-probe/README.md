# Exact-expression lookup in Hono

Run the regression check with a release binary and a clean, unmodified [Hono v4.6.10 checkout](https://github.com/honojs/hono/tree/d4052153d8085bb33f48a76c3a113ceccb33c5cd). Hono is published by Yusuke Wada and the Hono contributors under the [MIT license](https://github.com/honojs/hono/blob/d4052153d8085bb33f48a76c3a113ceccb33c5cd/LICENSE).

```sh
python3 -B benchmarks/ranking-probe/check.py /path/to/astrograph /path/to/hono --scope-limit 10
```

The check requires both exact expressions in the top five lexical hits and all four labeled uses in the scoped search. Omitting `--scope-limit 10` tests the five-hit scoped limit, which missed one use in the original run. The [frozen experiment](https://github.com/mortenbroesby/astrograph/tree/74bf1f397ae31bc0d7d4354b9fe6f67a1b17dd99/benchmarks/ranking-probe) contains the original runners, raw observations, and application-trace comparison.
