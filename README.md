[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/afox63375-maker/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/afox63375-maker/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

# Futoshiki Blitz: Fastest Inequality Grid Solver

`main.py` (Python 3.13, standard library only) solves a batch of Futoshiki
puzzles read from `/input/<id>.in` and writes the solved grids to
`/output/<id>.out`; run by hand with no `/input` file it falls back to
stdin/stdout for the brief's sample check.

Approach: every cell keeps its possible values as a bitmask. A work queue
of cells whose mask just shrank drives propagation — a settled cell clears
its value from its row/column peers, and each inequality `a < b` trims `a`
below `b`'s largest remaining value and `b` above `a`'s smallest. When the
queue drains, the rows and columns that changed are scanned for hidden
singles, which are settled and fed back into the queue. Search branches on
the unsettled cell with the fewest remaining values (ties broken by
inequality degree), copies the short mask list per branch, propagates each
candidate value, and tries the surviving branches tightest-first.
