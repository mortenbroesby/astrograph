# Area 3 · measured search attempts

[Scoring, retrieval routes and recovery](ranking.md) · 15 December 2026

A is Astrograph 2.4.0. J is jCodeMunch 1.108.543. Cells give public
actions / full response bytes / milliseconds summed from request to reply.
Initialization and tool listing contribute bytes and time. Process exit,
client-side grading and provider costs are excluded. Both runs reversed
the order of the tools relative to each other. Each question used a new
server. Each repository and repetition had its own cache.

## Preparation

Astrograph used on-demand search. The comparator indexed once per repository
per run and issued one warm-up search. Charge this separately once for the
series or add it to the first question for a cold start.

| Repository | Run 1 | Run 2 |
| --- | --- | --- |
| express | 2/9776/11018 | 2/9776/3327 |
| fastapi | 2/12492/19757 | 2/12492/13946 |
| gin | 2/9769/2717 | 2/9769/2174 |
| dev | 2/8409/1503 | 2/8408/1058 |
| held | 2/8476/1057 | 2/8477/1166 |

## Ranked results

The two runs agreed on the first eligible path and the first complete source
anchor. A dash means no match by five. The first cost column for each run
stops on the matching body or exhaustion. Both tools still completed the
full lookup for rank grading. For the TypeScript probes the separate
[question table](ranking.md#which-declaration-did-we-get) defines multiple
grades on the same result list, so only full costs appear.

| Repo | Query | Tool | Path | Anchor | Through answer 1 | Full 1 | Through answer 2 | Full 2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| express | router route handler | A | 1 | 3 | 1/21399/100 | 1/21399/100 | 1/21399/64 | 1/21399/64 |
| express | router route handler | J | 2 | — | 6/10931/3471 | 6/10931/3471 | 6/10931/2114 | 6/10931/2114 |
| express | middleware | A | 1 | — | 1/22559/79 | 1/22559/79 | 1/22559/60 | 1/22559/60 |
| express | middleware | J | 1 | 4 | 5/11961/5084 | 6/13122/5091 | 5/11961/2070 | 6/13122/2077 |
| express | error exception | A | 1 | 1 | 1/22223/85 | 1/22223/85 | 1/22223/79 | 1/22223/79 |
| express | error exception | J | 3 | 3 | 4/9784/3640 | 6/13883/3666 | 4/9784/2061 | 6/13883/2076 |
| express | request response | A | 1 | 1 | 1/21913/98 | 1/21913/98 | 1/21913/68 | 1/21913/68 |
| express | request response | J | — | — | 6/17429/4665 | 6/17429/4665 | 6/17429/2291 | 6/17429/2291 |
| express | param bind | A | 1 | — | 1/21887/92 | 1/21887/92 | 1/21887/73 | 1/21887/73 |
| express | param bind | J | 1 | — | 6/13511/4439 | 6/13511/4439 | 6/13511/2204 | 6/13511/2204 |
| fastapi | router route handler | A | 1 | — | 1/23765/357 | 1/23765/357 | 1/23765/242 | 1/23765/242 |
| fastapi | router route handler | J | 1 | — | 6/17969/2655 | 6/17969/2655 | 6/17969/2142 | 6/17969/2142 |
| fastapi | middleware | A | 1 | 1 | 1/23234/266 | 1/23234/266 | 1/23234/205 | 1/23234/205 |
| fastapi | middleware | J | 1 | 1 | 2/10478/2168 | 6/16852/2208 | 2/10478/1993 | 6/16852/2030 |
| fastapi | error exception | A | 1 | 2 | 1/23852/326 | 1/23852/326 | 1/23852/255 | 1/23852/255 |
| fastapi | error exception | J | 1 | 1 | 2/8947/2283 | 6/13204/2321 | 2/8947/2169 | 6/13204/2203 |
| fastapi | request response | A | — | — | 1/24897/377 | 1/24897/377 | 1/24897/279 | 1/24897/279 |
| fastapi | request response | J | — | — | 6/52885/2309 | 6/52885/2309 | 6/52885/2085 | 6/52885/2085 |
| fastapi | param bind | A | 2 | — | 1/24858/309 | 1/24858/309 | 1/24858/219 | 1/24858/219 |
| fastapi | param bind | J | 2 | — | 6/11578/2435 | 6/11578/2435 | 6/11578/2065 | 6/11578/2065 |
| gin | router route handler | A | 2 | — | 1/23610/34 | 1/23610/34 | 1/23610/35 | 1/23610/35 |
| gin | router route handler | J | — | — | 6/12854/1636 | 6/12854/1636 | 6/12854/1772 | 6/12854/1772 |
| gin | middleware | A | 1 | — | 1/24518/38 | 1/24518/38 | 1/24518/38 | 1/24518/38 |
| gin | middleware | J | — | — | 6/13912/1617 | 6/13912/1617 | 6/13912/1673 | 6/13912/1673 |
| gin | error exception | A | 1 | 1 | 1/22325/35 | 1/22325/35 | 1/22325/38 | 1/22325/38 |
| gin | error exception | J | 1 | 1 | 2/8091/1860 | 6/10555/1886 | 2/8091/1704 | 6/10555/1728 |
| gin | request response | A | 1 | 1 | 1/23759/39 | 1/23759/39 | 1/23759/37 | 1/23759/37 |
| gin | request response | J | 3 | 3 | 4/11775/1625 | 6/13101/1638 | 4/11775/1670 | 6/13101/1682 |
| gin | param bind | A | 3 | — | 1/23487/37 | 1/23487/37 | 1/23487/39 | 1/23487/39 |
| gin | param bind | J | — | — | 6/11166/1645 | 6/11166/1645 | 6/11166/1623 | 6/11166/1623 |
| dev | computeFee | A | n/a | n/a | n/a | 1/19807/52 | n/a | 1/19807/38 |
| dev | computeFee | J | n/a | n/a | n/a | 6/9978/1890 | n/a | 6/9978/1688 |
| dev | convert | A | n/a | n/a | n/a | 1/19319/35 | n/a | 1/19319/32 |
| dev | convert | J | n/a | n/a | n/a | 2/6832/1490 | n/a | 2/6832/1603 |
| held | reserveSeat | A | n/a | n/a | n/a | 1/19857/32 | n/a | 1/19857/36 |
| held | reserveSeat | J | n/a | n/a | n/a | 6/10075/1554 | n/a | 6/10075/1570 |
| held | convert | A | n/a | n/a | n/a | 1/19343/31 | n/a | 1/19343/34 |
| held | convert | J | n/a | n/a | n/a | 2/6852/1701 | n/a | 2/6852/1507 |
