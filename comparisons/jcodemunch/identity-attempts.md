# Area 2 · measured attempts

[Protocol, edits and decision](identity.md) · 15 December 2026

A is Astrograph 2.4.0. J is jCodeMunch 1.108.542. Numeric cells give
public actions / complete serialized reply bytes / elapsed milliseconds.
Setup includes MCP initialization, tool listing, preparation and original
lookup. Recovery starts with the saved read and includes immediate discovery
and, when necessary, preparation and another discovery. Later diagnostic
probes are excluded from that total. The separate direct route gives calls
and bytes after initialization.

Old means the original indexed result no longer identifies the current
target. Stale is explicit refusal. Empty means no body. Rebound means a different declaration now has the original qualified name. Complete requires
the entire independently labelled set, including both copies or the
expected removal. The saved ID alone can still identify one valid copy.

| Case | Run | Tool | Setup | Saved | Immediate discovery | Complete | Preparation + discovery | Complete | Saved again | Through recovery | Direct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| move | 1 | A | 4/20690/148.01 | stale | 3/2233/11.66 | yes | 4/2348/76.89 | yes | stale | 4/2329/15.82 | 2/2374 |
| move | 1 | J | 3/9094/1677.5 | old | 2/2275/15.09 | no | 3/2770/108.26 | yes | empty | 6/5694/132.95 | — |
| move | 2 | A | 4/20690/129.64 | stale | 3/2233/13.41 | yes | 4/2348/73.24 | yes | stale | 4/2329/18.25 | 2/2374 |
| move | 2 | J | 3/9093/1703.35 | old | 2/2275/12.65 | no | 3/2770/108.5 | yes | empty | 6/5694/130.23 | — |
| rename | 1 | A | 4/20690/137.71 | stale | 3/1446/13.33 | yes | 4/1561/72.94 | yes | stale | 4/1542/17.67 | 2/1280 |
| rename | 1 | J | 3/9093/1778.5 | old | 1/1876/6.89 | no | 3/2818/106.79 | yes | empty | 5/5354/122.96 | — |
| rename | 2 | A | 4/20690/143.94 | stale | 3/1446/11.95 | yes | 4/1561/71.29 | yes | stale | 4/1542/16.25 | 2/1280 |
| rename | 2 | J | 3/9093/1707.58 | old | 1/1876/6.96 | no | 3/2818/102.13 | yes | empty | 5/5354/118.27 | — |
| copy | 1 | A | 4/20690/137.87 | current | 5/3777/10.54 | yes | 6/3892/74.8 | yes | current | 6/4045/12.71 | 3/3819 |
| copy | 1 | J | 3/9093/1815.42 | current | 2/2273/11.95 | no | 4/3971/119.5 | yes | current | 7/6891/141.16 | — |
| copy | 2 | A | 4/20690/133.42 | current | 5/3777/17.31 | yes | 6/3892/78.81 | yes | current | 6/4045/20.45 | 3/3819 |
| copy | 2 | J | 3/9094/1691.05 | current | 2/2273/11.46 | no | 4/3971/116.65 | yes | current | 7/6891/136.66 | — |
| delete | 1 | A | 4/20690/146.7 | stale | 1/691/3.58 | yes | 2/803/50.78 | yes | stale | 2/787/7.25 | 1/929 |
| delete | 1 | J | 3/9093/1721.81 | old | 2/2275/11.83 | no | 2/1656/96.16 | yes | empty | 5/4580/116.31 | — |
| delete | 2 | A | 4/20690/137.93 | stale | 1/691/4.51 | yes | 2/803/42.73 | yes | stale | 2/787/7.53 | 1/929 |
| delete | 2 | J | 3/9094/1689.34 | old | 2/2275/11.25 | no | 2/1656/87.3 | yes | empty | 5/4580/107.29 | — |
| decoy | 1 | A | 4/20690/137.96 | stale | 4/3517/9.26 | yes | 5/3632/71.35 | yes | stale | 5/3613/11.37 | 3/3827 |
| decoy | 1 | J | 3/9094/1709.4 | old | 2/2286/13.38 | no | 3/3285/102.71 | yes | empty | 6/6231/126.07 | — |
| decoy | 2 | A | 4/20690/149.14 | stale | 4/3517/14.9 | yes | 5/3632/77.94 | yes | stale | 5/3613/18.37 | 3/3827 |
| decoy | 2 | J | 3/9093/1692.54 | old | 2/2286/16.41 | no | 3/3285/109.84 | yes | empty | 6/6231/134.95 | — |
| shift | 1 | A | 4/20690/138.53 | stale | 3/2242/13.32 | yes | 4/2357/71.35 | yes | stale | 4/2338/18.32 | 2/2382 |
| shift | 1 | J | 3/9094/1728.01 | old | 2/2286/12.1 | no | 3/2864/101.51 | yes | current | 6/5810/124.21 | — |
| shift | 2 | A | 4/20690/134.27 | stale | 3/2242/8.1 | yes | 4/2357/71.87 | yes | stale | 4/2338/10.36 | 2/2382 |
| shift | 2 | J | 3/9093/1744.8 | old | 2/2286/11.46 | no | 3/2864/109.11 | yes | current | 6/5810/129.06 | — |
| swap | 1 | A | 4/20690/139.6 | stale | 3/2251/11.97 | yes | 4/2366/70.73 | yes | stale | 4/2347/17.1 | 2/2390 |
| swap | 1 | J | 3/9094/1676.17 | old | 2/2286/12.89 | no | 3/2826/106.37 | yes | rebound | 6/5772/129.01 | — |
| swap | 2 | A | 4/20690/134.39 | stale | 3/2251/8.42 | yes | 4/2366/68.79 | yes | stale | 4/2347/12.15 | 2/2390 |
| swap | 2 | J | 3/9094/1727.94 | old | 2/2286/12.25 | no | 3/2826/103.5 | yes | rebound | 6/5772/125.79 | — |
| held | 1 | A | 4/20690/135.96 | stale | 4/3517/13.11 | yes | 5/3632/70.5 | yes | stale | 5/3613/18.08 | 3/3827 |
| held | 1 | J | 3/9094/1674.15 | old | 2/2286/12.13 | no | 3/3279/110.59 | yes | empty | 6/6225/132.18 | — |
| held | 2 | A | 4/20690/137.23 | stale | 4/3517/11.03 | yes | 5/3632/71.84 | yes | stale | 5/3613/15.62 | 3/3827 |
| held | 2 | J | 3/9094/1645.81 | old | 2/2286/13.72 | no | 3/3279/108.95 | yes | empty | 6/6225/132.64 | — |
