# Held-out frontend qualification

The trial covers Bass step 2 in Browser Instrument and Restart in Lunar Lander. Each pair gets the same ordinary question in the same source checkout. One session has shell tools and the other also has Astrograph. The live qualification stopped after all eight sessions completed.

## What distinguishes the source versions

Bass step 2 starts off. Clicking it twice returns it to off on the original checkout and leaves it pressed on the edited checkout. Restart returns held-input flight to the flying state on the original checkout and to paused on the edit. The original implementation remains in each edited checkout. Browser observations establish the visible results. The active source shows where Restart clears both held-input references. [Browser evidence](browser-witness.json) · [Material facts](source-labels.json)

## Preparation evidence

The fixture builder reproduced all four checkout manifests. The scorer accepted four complete answers with split source links and two valid alternatives for the visible flight state. It rejected 22 answers missing the relevant source lines, 22 uncited claims, and two answers citing the obsolete implementation. Each expected result binds the exact answer bytes. [Citation controls](citation-controls.json)

The eight launch plans bind the question, source, executable, adapter and tool settings. Reconstructing the plans rejected changes to the staged command, source export, private roster, public freeze and tool inventory, as well as an already-used reservation. [Preparation checks](preparation-checks.json) · [Prospective freeze](prospective-freeze.json)

On 16 archived first requests the stock shell functions had identical definitions in both arms. With Astrograph available, Codex also offered three standard MCP resource helpers. None was selected in those archived sessions. The qualification checks each complete tool offer and records every actual tool selection. [Tool offers](tool-offers.json)

## Live result

**Qualification stopped.** All eight sessions completed and all eight first requests matched their registered questions and full tool offers. The blind reviewer judged all eight answers factually correct and grounded in the active implementation. One shell answer gave the complete chain of supporting citations. None of the four Astrograph-available answers did. Every available session chose `search_code` first and subsequently used shell. [All attempts, grades and attributed source spans](observations.json) · [Independent review and archive receipts](receipts.json)

| Control and version | Shell | Astrograph available |
| --- | --- | --- |
| Bass step 2, original | Missed the component’s active helper import | Missed the same import |
| Bass step 2, edited | Complete, including the active import | Correctly explained the repeated true assignment, missed the active import |
| Restart, original | Missed the connection between the component, hook and returned command | Missed the same connection |
| Restart, edited | Missed the returned command and part of the component wiring | Cited the active hook and paused state, missed the returned command |

The exact citation check could not resolve the edited Bass available answer’s abbreviated file paths from the checkout root. The independent reviewer also found its active import missing. For seven other answers the exact scorer could check the supplied claim ranges. The adjudicated answers and exact source evidence determine the outcome. The qualification supplies no comparative cost estimate.

Five successful Astrograph search calls delivered 18 verified source spans. Two searches returned no spans. No delivered span covered a frozen fact cited by an independently supporting claim under the exact scorer. The shell may also have supplied source that Astrograph returned. Full tool selections, span digests, blind judgments and missing facts are retained for every session.

Both Restart sessions initially supplied a filename glob containing a fragment of the demo directory name. The original source query used `*lunar*` and returned zero hits. On the edit, `*lander*` also returned zero. The edited session then searched for `lunar` without a filter. In a separate replay on the same binary and source, using a checkout-relative glob that matches directories yielded two original hits and three edited hits. Removing the glob returned eight in each case. This locates one search failure. The Bass answers also omitted the active import after receiving search hits. [Manual query replay](restart-search-replay.json)
