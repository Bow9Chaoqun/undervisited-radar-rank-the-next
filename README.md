# Undervisited Radar: Rank the Next Breakout

[![make.fun bounty](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/Bow9Chaoqun/undervisited-radar-rank-the-next/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/Bow9Chaoqun/undervisited-radar-rank-the-next/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

Entry for make.fun's [Undervisited Radar](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4) bounty: given a weekly snapshot of games, name the undervisited ones (under 25k visits) most likely to break out to 100k visits, choosing both the ranking and how many to name.

## How it works

`main.py` is pure-stdlib Python. For every eligible game it cleans one-day spikes out of the daily-visit series, fits a flat-head plus log-linear growth episode (best split point, capped squared error), and builds 42 trajectory features from the fitted level, slope, episode age and 30-day projections. A ridge margin model predicts log future visits; the margin over the 100k threshold feeds logistic heads (full, margin-only, pairwise-rank and young-game variants) that estimate breakout probability.

A week model then infers a posterior over week types (zero / quiet / normal / viral) from six aggregate features of the margins, blending a zero-week logistic head with Gaussian class centres and the practice prior. Picks are ranked by a posterior-dependent mix of the heads, and the pick count is chosen by an exact dynamic program over the (hits, discounted-gain) distribution that maximises expected pass points at the 0.2/0.4/0.6 bars, hedging class-conditional rates with unconditional ones. A quiet-week guard trims a hedged three-pick list back to two when the third pick still looks strong, since with two breakouts a 0.6 pass needs both hits in the top two ranks.

All fitted weights ship inside `main.py` as one base85 blob of 166 int16 values, so the program is a single deterministic file with no data dependencies.

## Running it

The program reads every `*.in` snapshot in `MAKEFUN_INPUT_DIR` (default `/input`, else `input/`) and writes `{"ranked": [...]}` to the matching `*.out` file in `MAKEFUN_OUTPUT_DIR` (default `/output`, else `output/`):

```
python3 main.py
```
