# A-Maze-Ing 42 — Full Project Explanation

## What the project does

Generates a maze, displays it in the terminal with colors, writes it to a file, and shows the shortest solution path. Every maze contains the number **"42"** hidden as solid blocks in the bottom-right corner. It is a 42 School project.

---

## How to run it

```bash
make install      # installs flake8 and mypy (only needed once)
make run          # runs: python3 a_maze_ing.py config.txt
make lint         # flake8 (style) + mypy (type checking)
make lint-strict  # mypy --strict (all functions must have type annotations)
make debug        # runs under pdb debugger
make clean        # removes __pycache__, .mypy_cache, .pyc files
```

Interactive controls once running:
| Key | Action |
|-----|--------|
| `r` | Regenerate with a new random seed |
| `p` | Toggle the solution path (dots) |
| `c` | Cycle wall colour (6 presets) |
| `4` | Highlight the "42" pattern cells |
| `q` | Quit |

---

## Execution order — which file runs first

```
python3 a_maze_ing.py config.txt
         │
         ├─ 1. config_parser.py   reads and validates config.txt
         │
         ├─ 2. generator.py       builds the maze in memory (7-step pipeline)
         │
         ├─ 3. writer.py          serialises the maze to maze.txt
         │
         └─ 4. display.py         launches the interactive terminal viewer
```

`a_maze_ing.py` is the only entry point — it orchestrates all the others.

---

## The single most important concept: the wall bitmask

Every maze cell is stored as **one integer between 0 and 15**. Each of the 4 bits represents one wall:

```
Bit 3 (value 8) = West  wall
Bit 2 (value 4) = South wall
Bit 1 (value 2) = East  wall
Bit 0 (value 1) = North wall
```

If the bit is **1**, the wall is **closed** (solid). If it is **0**, the wall is **open** (passage).

**Reading examples:**
| Hex | Binary | Meaning |
|-----|--------|---------|
| `0xF` | `1111` | All 4 walls closed — a sealed box |
| `0x0` | `0000` | All 4 walls open — free space |
| `0x9` | `1001` | Bits 3 and 0 → West + North walls closed |
| `0x6` | `0110` | Bits 2 and 1 → South + East walls closed |
| `0xA` | `1010` | Bits 3 and 1 → West + East walls closed |

**Three bit operations used everywhere in the code:**
```python
cell &= ~WALL_BIT[dir]   # CARVE (remove) a wall — clears the bit
cell |=  WALL_BIT[dir]   # ADD a wall            — sets the bit
cell &   WALL_BIT[dir]   # TEST if wall exists   — non-zero = wall present
```

Everything else in the project is reading and writing these bits. If you understand this, you understand 80% of the code.

---

## File 1 — `a_maze_ing.py` (entry point)

**Lines 17–25:** `main()` validates that exactly one argument (the config file path) is passed.

**Lines 29–36:** Calls `parse_config(argv[1])`. Catches `FileNotFoundError` and `ValueError`.

**Lines 38–50:** Creates `MazeGenerator(**config)` and calls `.generate()`. Catches any generation errors.

**Lines 52–57:** Calls `write_maze(gen, output_file)` to save `maze.txt`. Catches I/O errors.

**Lines 59–65:** Prints a summary: dimensions, seed used, whether perfect, solution length.

**Line 67:** Calls `interactive_loop(gen)` — enters the live viewer.

The flow is always: **Parse → Generate → Write → Display**.

---

## File 2 — `config_parser.py` (settings reader)

### `parse_config(filepath)` — lines 12–53

Reads the file line by line:
- Strips whitespace, skips `#` comments and blank lines.
- Uses `line.partition("=")` — splits into `(before, "=", after)` at the **first** `=` only. This means values can safely contain `=`.
- Normalises all keys to uppercase.
- Checks that all required keys are present: `WIDTH HEIGHT ENTRY EXIT OUTPUT_FILE PERFECT`.
- Delegates type coercion to `_validate()`.

### `_parse_coord(raw, key)` — lines 56–77

Parses `"x,y"` strings into integer tuples. Validates exactly 2 comma-separated parts and that both are integers.

### `_validate(raw)` — lines 80–140

**WIDTH / HEIGHT (lines 94–103):** Must be integers ≥ 3.

**ENTRY / EXIT (lines 105–119):** Parsed to `(x, y)` tuples. Validates both are within maze dimensions. Validates entry ≠ exit.

**PERFECT (lines 121–124):** Accepts `"true"/"false"/"1"/"0"/"yes"/"no"` (case-insensitive).

**OUTPUT_FILE (lines 126–128):** Must be a non-empty string.

**SEED (lines 131–136):** Optional. If present, parsed to int. Defaults to `None` (random).

**ALGORITHM (line 138):** Optional. Defaults to `"dfs"`.

---

## File 3 — `generator.py` (maze engine)

This is the heart of the project. `generate()` runs a 7-step pipeline.

### Constants defined at the top (lines 1–53)

```python
NORTH = 0,  EAST = 1,  SOUTH = 2,  WEST = 3

WALL_BIT  = {NORTH: 1, EAST: 2, SOUTH: 4, WEST: 8}
DELTA     = {NORTH: (0,-1), EAST: (1,0), SOUTH: (0,1), WEST: (-1,0)}
OPPOSITE  = {NORTH: SOUTH, EAST: WEST, SOUTH: NORTH, WEST: EAST}
DIR_LETTER = {NORTH: "N", EAST: "E", SOUTH: "S", WEST: "W"}
```

`DELTA` gives the `(dx, dy)` offset for each direction.
`OPPOSITE` is used by `_carve_wall` to update both sides of a wall.

---

### The "42" pattern (lines 55–82)

```python
PATTERN_42 = frozenset({
    (0,0),(2,0),(4,0),(5,0),(6,0),   # row 0
    (0,1),(2,1),(6,1),                # row 1
    (0,2),(1,2),(2,2),(4,2),(5,2),(6,2),  # row 2
    (0,3),(4,3),                      # row 3
    (0,4),(4,4),(5,4),(6,4),          # row 4
})
```

This is a 7-wide × 5-tall set of relative `(dx, dy)` offsets that together draw the digits 4 and 2.

---

### `__init__` (lines 109–134)

Creates the object. Validates dimensions ≥ 3. Stores entry, exit, perfect flag. Creates `random.Random(seed)` — when `SEED` is set this makes every run identical.

---

### Step 1 — `_init_grid()` (lines 156–158)

Creates a 2D list `height × width`. Every cell starts at `0xF` — all four walls closed.

---

### Step 2 — `_reserve_42()` (lines 171–192)

Before any carving:
- Checks if maze is large enough: needs at least 11 wide and 9 tall (7+2+2 and 5+2+2).
- If too small, prints a warning and skips the pattern.
- Calculates the top-left offset: `ox = width - 9`, `oy = height - 7` (bottom-right, 2-cell margin).
- Marks all 35 pattern cells as **already visited** in the visited array.

Because DFS only carves into unvisited cells, it routes around all of these. The "42" stays solid forever — no post-processing needed.

---

### Step 3 — `_carve_dfs()` (lines 194–221)

Algorithm: **Recursive Backtracker** written **iteratively** with an explicit Python list as a stack (to avoid hitting Python's recursion depth limit on large mazes).

```
1. Create a visited array. Pre-mark pattern cells as visited.
2. Start at the entry cell. Mark it visited. Push onto stack.
3. While the stack is not empty:
   a. Peek at the top of the stack (current cell).
   b. Shuffle the 4 directions: self.rng.shuffle(dirs)
   c. For each shuffled direction:
      - Calculate the neighbor: nx = x + DELTA[dir][0], etc.
      - If neighbor is in-bounds AND unvisited:
        → _carve_wall(x, y, dir)
        → mark neighbor visited
        → push neighbor onto stack
        → break (only one move per iteration)
   d. If no direction found (all neighbors visited or out of bounds):
      → pop the stack (backtrack)
```

This produces a **spanning tree**: every cell reachable from every other cell via exactly one path — a perfect maze.

**`_carve_wall(x, y, direction)` (lines 164–169):**
```python
nx, ny = x + DELTA[direction][0], y + DELTA[direction][1]
self.grid[y][x]   &= ~WALL_BIT[direction]           # remove wall from current cell
self.grid[ny][nx] &= ~WALL_BIT[OPPOSITE[direction]] # remove the same wall from neighbor's side
```
Both cells must agree that the wall is open — that is why both are updated.

---

### Step 4 — `_enforce_borders()` (lines 223–241)

After DFS, restores all outer-edge walls by OR-ing the appropriate `WALL_BIT` onto every border cell. Then opens exactly one wall on the entry cell and one on the exit cell:
- North edge (y == 0): carve North wall.
- South edge (y == height-1): carve South wall.
- West edge (x == 0): carve West wall.
- East edge (x == width-1): carve East wall.

---

### Step 5 — `_add_loops()` (lines 243–267, only when `PERFECT=False`)

Removes roughly 15% of internal walls to create multiple routes:
- Target: `max(1, (width * height) // 7)` removals.
- Up to 10,000 random attempts: 50% chance pick a random East wall, 50% a random South wall.
- Skips any wall if either endpoint is a pattern cell.
- Decrements counter when a wall is successfully removed.

---

### Step 6 — `_fix_open_areas()` (lines 269–286)

Scans every 3×3 block. If `_is_open_3x3()` returns True (all internal walls gone), adds one East-West wall at the top-left cell of that block. Prevents large open rooms.

---

### Step 7 — `_solve()` (lines 289–333) — BFS shortest path

**Why BFS and not DFS?** BFS visits cells in order of distance from the start, so the very first time it reaches the exit it has found the shortest path. DFS would find *a* path, not necessarily the shortest.

```
1. Initialise:
   prev[entry] = None
   queue = deque([entry])

2. BFS loop:
   Dequeue current cell.
   If current == exit: stop.
   For each direction:
     - If wall is OPEN: cell & WALL_BIT[dir] == 0
     - AND neighbor is in-bounds
     - AND neighbor not in prev (unvisited):
       → prev[neighbor] = (current_cell, direction)
       → enqueue neighbor

3. Reconstruct path (backward):
   Start at exit.
   Follow prev pointers back to entry.
   At each step, append DIR_LETTER[direction].
   Reverse the collected list → entry-to-exit order.
```

Returns `['S', 'S', 'E', 'E', ...]` — one letter per step.

---

## File 4 — `writer.py` (output formatter)

**What it writes (`maze.txt`):**

```
A9579551539553915553    ← row 0: one uppercase hex digit per cell (0x0–0xF)
AC55693C7C693AAA9556    ← row 1
...                     ← (height rows total)
                        ← blank line
0,0                     ← entry x,y
19,14                   ← exit x,y
SSEEEESENNESES...       ← solution: one letter per move (N/E/S/W)
```

`format(cell, "X")` converts each 0–15 integer to uppercase hex `0`–`F`.

---

## File 5 — `display.py` (terminal viewer)

### `render()` (lines 29–125)

Draws the maze using Unicode box-drawing characters:

```
┌─┬─┐     top border row
│ │ │     cell row (│ = wall present, space = open)
├─┼─┤     inner separator row
└─┴─┘     bottom border row
```

Full character list: `┌ ─ ┬ ┐ │ ├ ┤ ┼ └ ┴ ┘ ▓ ·`

**For every row pair it:**
1. Draws a **horizontal separator** — checks the **North wall bit** of each cell to decide `─` (wall present) or a gap.
2. Draws a **cell row** — checks the **West wall bit** to decide `│` or space. Cell content:
   - `S` = entry cell
   - `E` = exit cell
   - `·` = part of the solution path
   - `▓` = "42" pattern cell (when highlighted)
   - ` ` = empty

**Solution path reconstruction (lines 57–66):**
Starts at entry, walks each direction letter from the solution list, builds a set of `solution_cells` for highlighting.

**ANSI colours:** Only emitted when `sys.stdout.isatty()` returns True. This prevents escape codes appearing when output is piped to a file.

### `interactive_loop()` (lines 128–196)

A REPL-style loop:
- `r` → creates a new `MazeGenerator` with a random seed and regenerates.
- `p` → toggles `show_solution` flag.
- `c` → increments `colour_idx` (mod 6).
- `4` → toggles `highlight_42` flag.
- `q` → exits.
- Catches `EOFError` (Ctrl+D) and `KeyboardInterrupt` (Ctrl+C) cleanly.

Screen is cleared before each redraw using `\033[2J` (erase screen) + `\033[H` (move cursor to top).

---

## Configuration file — `config.txt`

```ini
WIDTH=20          # Maze width in cells (must be ≥ 3)
HEIGHT=15         # Maze height in cells (must be ≥ 3)
ENTRY=0,0         # Entry point x,y (top-left = 0,0)
EXIT=19,14        # Exit point x,y
OUTPUT_FILE=maze.txt
PERFECT=True      # True = single path only | False = ~15% loops added
SEED=42           # Fixed seed → same maze every run (optional)
ALGORITHM=dfs     # Only dfs is supported
```

---

## Quick-reference: key questions for an evaluation

| Question | File and lines |
|----------|---------------|
| What does each bit in a cell represent? | `generator.py` lines 21–32 |
| How does `_carve_wall` keep both cells consistent? | `generator.py` lines 164–169 |
| Why is DFS written with a stack instead of recursion? | `generator.py` lines 194–221 |
| How does the "42" pattern stay intact through carving? | `generator.py` lines 171–192 |
| Why BFS for solving and not DFS? | `generator.py` lines 289–333 |
| What does `PERFECT=False` change? | `generator.py` lines 243–267 |
| How does the config parser handle values containing `=`? | `config_parser.py` lines 28–45 |
| How does boolean parsing work for PERFECT? | `config_parser.py` lines 121–124 |
| What does each section of `maze.txt` contain? | `writer.py` lines 8–15 |
| How does the renderer decide `│` vs space? | `display.py` lines 99–107 |
| How does the renderer decide `─` vs gap in separators? | `display.py` lines 109–116 |
