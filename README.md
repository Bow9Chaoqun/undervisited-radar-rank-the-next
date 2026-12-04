# Undervisited Radar: Rank the Next Breakout

[![make.fun bounty](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/Bow9Chaoqun/undervisited-radar-rank-the-next/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/Bow9Chaoqun/undervisited-radar-rank-the-next/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

Entry for make.fun's [Undervisited Radar: Rank the Next Roblox Breakout](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4) bounty.

Given a snapshot of game records (total visits, favorites, session length,
age, and 14 days of daily visits), `main.py` ranks the games under 25,000
visits most likely to pass 100,000 visits within 30 days, or returns an
empty list for weeks where nothing is expected to break out.

## Approach

- **Robust growth fit.** Each game's daily series is fit in log space.
  Single-day spikes (a >=5x one-day jump, the classic fade-out trap) are
  truncated: the trend is fit on the pre-spike segment and the level is
  never extrapolated across the spike.
- **Mechanistic projection.** Future 30-day visits are projected as
  `level * F(g, D)`, where `g` is the shrunk log-growth rate (blended from
  full-window, recent, and recency-weighted slopes, plus a week-drift
  term) and `D` is a growth duration driven by staying-power signals:
  favorite rate and average session length. A lognormal noise model
  converts the projection into P(reach 100,000). Two fitted parameter
  sets are ensembled by logit averaging.
- **New launches (age <= 6).** A ridge regression on launch features
  (level with a saturation cap for launch-hype fades, slope, favorite
  rate, session length, week drift) predicts log future visits.
- **Late risers.** A small week-dependent mixture component covers flat
  games that only start rising after the snapshot.
- **Week typing and list length.** The platform drift (median log-slope
  of established games) gives a posterior over zero/quiet/normal/viral
  weeks. The pick count 0..10 is chosen by exact dynamic programming
  (Poisson-binomial over all games, subset-sum over picks) maximizing
  expected points across the 0.2/0.4/0.6 score bars, so zero-breakout
  weeks correctly produce an empty list.

Parameters were fit offline on the 12 public practice snapshots
(leave-one-snapshot-out: passes 9/9 at the 0.2 and 0.4 bars, 6/9 at 0.6,
and 3/3 zero-breakout weeks). Pure Python 3 standard library, deterministic,
~0.1 s per snapshot.

## Run

The grader runs `main.py` (Python 3.13) once per case: it reads
`/input/<id>.in` and writes `{"ranked": [...]}` to `/output/<id>.out`.
For local testing: `python3 main.py <input.in> <output.out>`.

## License

MIT
