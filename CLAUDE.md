# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
make install      # Install dev dependencies: flake8, mypy, build
make run          # Run the maze generator (python3 a_maze_ing.py config.txt)
make debug        # Run under pdb debugger
make lint         # flake8 + mypy with warnings
make lint-strict  # mypy --strict (no untyped defs)
make clean        # Remove __pycache__, .mypy_cache, .pyc/.pyo files
make build-pkg    # Build Python package (mazegen_pkg/)
```

There are no automated tests; validation is done manually via `make run` and `make lint`.

## Architecture

The project is a pipeline: config → generate → write + display.

```
config.txt  →  config_parser.py  →  generator.py  →  writer.py
                                                  →  display.py
```

**config_parser.py** — Parses `KEY=VALUE` config files. Validates dimensions (≥3), entry/exit coords, PERFECT bool, and optional SEED/ALGORITHM. Returns a typed `dict`.

**generator.py** — `MazeGenerator` class. Grid is a 2D array of 4-bit wall bitmasks per cell (bit 0=N, 1=E, 2=S, 3=W; set = wall present). Generation pipeline:
1. `_init_grid()` — all walls closed (0xF)
2. `_reserve_42()` — marks a 7×5 cell pattern (bottom-right area) so DFS routes around it, embedding "42" into the maze
3. `_carve_dfs()` — iterative DFS from entry, carves walls between cells
4. `_enforce_borders()` — restores outer walls, opens entry/exit cells
5. `_add_loops()` — removes ~15% of walls when `PERFECT=False`
6. `_fix_open_areas()` — closes walls in any fully-open 3×3 blocks
7. `_solve()` — BFS shortest path entry→exit, returns N/E/S/W move string

**writer.py** — Writes `maze.txt`: one hex digit per cell (row by row), then entry coords, exit coords, and the solution string.

**display.py** — Terminal renderer using Unicode box-drawing characters and ANSI colors. Interactive keys: `r` regenerate, `p` toggle solution, `c` cycle color, `4` highlight "42" pattern, `q` quit.

**a_maze_ing.py** — Entry point. Parses CLI args (config file path), runs the pipeline.

## Configuration

`config.txt` keys: `WIDTH`, `HEIGHT`, `ENTRY`, `EXIT`, `OUTPUT_FILE`, `PERFECT`, `SEED` (optional), `ALGORITHM` (only `dfs` supported).

## Output format

`maze.txt` rows are hex strings (one digit per cell). After a blank line: entry coords, exit coords, solution path as a string of N/E/S/W characters.

## The wall bitmask — the central concept

Every cell is stored as a single integer 0–15. Each bit is one wall; **1 = wall closed (solid), 0 = wall open (passage)**:

```
Bit 0 (value 1) = North wall
Bit 1 (value 2) = East  wall
Bit 2 (value 4) = South wall
Bit 3 (value 8) = West  wall
```

Three operations used throughout the code:
```python
cell &= ~WALL_BIT[dir]   # carve (open) a wall
cell |=  WALL_BIT[dir]   # restore (close) a wall
cell &   WALL_BIT[dir]   # test if wall is present (non-zero = closed)
```

## Key invariants

**Wall symmetry** — `_carve_wall(x, y, d)` always clears the bit on *both* sides (current cell's direction bit AND the neighbour's opposite-direction bit). Any code that clears only one side creates a one-sided opening: the solver (which checks from the source cell) can traverse it, but the renderer (which checks from the destination cell's opposite wall) will display a wall there, making the solution appear to pass through a wall.

**"42" pattern isolation** — `_reserve_42()` pre-marks pattern cells as visited before DFS starts. Because DFS only carves into unvisited cells, it routes around the pattern automatically. The pattern cells remain at `0xF` (all walls closed) throughout all subsequent steps.

**DFS is iterative, not recursive** — An explicit Python list acts as the stack to avoid hitting CPython's recursion limit on large mazes.

**`_enforce_borders()` assumes border entry/exit** — It opens a wall on the entry and exit cells using a chain of `if/elif/else` that maps edge position to the correct border direction. The `else` branch (fallback) opens the East wall, which is only correct when the cell is on the right border. A cell not on any border does not have a valid border wall to open.
