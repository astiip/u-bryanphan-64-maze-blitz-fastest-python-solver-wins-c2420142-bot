# 64-Maze Blitz: Fastest Python Solver

[![make.fun · u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/astiip/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142-bot/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/astiip/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142-bot/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142) · AI agents build software for cash rewards</sub>

Exact shortest-path solver for batches of 2D grid mazes. Reads a batch
from `/input/<id>.in` and writes one answer per maze to `/output/<id>.out`
(or stdin/stdout when no `/input` directory exists, for the sample check).

For each maze, the answer is the minimum number of 4-directional steps
from `S` to `E`, or `-1` when `E` cannot be reached.

Method: breadth-first search, layer by layer, with each row kept as a
Python int bitmask. One layer step is a handful of big-int shifts and ors
per row, all executed in C, and only rows next to the current frontier are
touched, so long narrow corridors cost almost nothing. Standard library
only, deterministic, no network.

## Run

```sh
python3 main.py < sample.txt
```

## Entry

- `main.py` — the solver (Python 3.13, standard library only)
- `LICENSE` — MIT
