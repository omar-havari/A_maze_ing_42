"""
Maze generation logic using the Recursive Backtracker (DFS) algorithm.

Wall bitmask per cell:
    Bit 0 (1) = North wall closed
    Bit 1 (2) = East  wall closed
    Bit 2 (4) = South wall closed
    Bit 3 (8) = West  wall closed

The "42" pattern is reserved *before* DFS runs, so the spanning-tree
carver routes around the pattern cells rather than through them.
This guarantees full connectivity of all non-pattern cells and a
valid BFS solution.
"""

import random
from collections import deque
from typing import Optional


# Direction constants
NORTH: int = 0
EAST:  int = 1
SOUTH: int = 2
WEST:  int = 3

WALL_BIT: dict[int, int] = {
    NORTH: 1,   # bit 0
    EAST:  2,   # bit 1
    SOUTH: 4,   # bit 2
    WEST:  8,   # bit 3
}

OPPOSITE: dict[int, int] = {
    NORTH: SOUTH,
    SOUTH: NORTH,
    EAST:  WEST,
    WEST:  EAST,
}

DELTA: dict[int, tuple[int, int]] = {
    NORTH: (0, -1),
    EAST:  (1,  0),
    SOUTH: (0,  1),
    WEST:  (-1, 0),
}

DIR_LETTER: dict[int, str] = {
    NORTH: "N",
    EAST:  "E",
    SOUTH: "S",
    WEST:  "W",
}

# "42" pattern: relative (dx, dy) in a 7-wide x 5-tall bounding box.
#
# Visualised (X = fully-walled cell):
#   X.X.XXX
#   X.X...X
#   XXX.XXX
#   X...X..
#   X...XXX
#
_PATTERN_42_REL: frozenset[tuple[int, int]] = frozenset({
    # "4": left col top-half only (rows 0-2), crossbar at row 2,
    #      right col full height
    (0, 0), (0, 1), (0, 2),
    (1, 2),
    (2, 0), (2, 1), (2, 2), (2, 3), (2, 4),
    # "2": top bar, drop on right, mid bar, drop on left, bottom bar
    (4, 0), (5, 0), (6, 0),
    (6, 1),
    (4, 2), (5, 2), (6, 2),
    (4, 3),
    (4, 4), (5, 4), (6, 4),
})

_PATTERN_WIDTH: int = 7
_PATTERN_HEIGHT: int = 5
_MIN_WIDTH: int = _PATTERN_WIDTH + 4
_MIN_HEIGHT: int = _PATTERN_HEIGHT + 4


class MazeGenerator:
    """Generate a maze using the Recursive Backtracker (DFS) algorithm.

    The "42" pattern is pre-marked before DFS so the carver routes
    around it, keeping the rest of the maze fully connected.

    Args:
        width:   Number of cells horizontally (>= 3).
        height:  Number of cells vertically   (>= 3).
        entry:   (x, y) tuple for the entry cell.  Defaults to (0, 0).
        exit_:   (x, y) tuple for the exit cell.
                 Defaults to (width-1, height-1).
        perfect: If True, produce a perfect maze (single path entry->exit).
                 If False, add extra openings for loops.
        seed:    Random seed for reproducibility.  None = non-deterministic.

    Example::

        gen = MazeGenerator(width=20, height=15, seed=42, perfect=True)
        gen.generate()
        for row in gen.grid:
            print([hex(c) for c in row])
        print("Solution:", gen.solution)
    """

    def __init__(
        self,
        width: int = 20,
        height: int = 15,
        entry: tuple[int, int] = (0, 0),
        exit_: Optional[tuple[int, int]] = None,
        perfect: bool = True,
        seed: Optional[int] = None,
    ) -> None:
        """Initialise generator parameters without running generation."""
        if width < 3 or height < 3:
            raise ValueError("Maze dimensions must be at least 3x3.")
        self.width:   int = width
        self.height:  int = height
        self.entry:   tuple[int, int] = entry
        self.exit:    tuple[int, int] = (
            exit_ if exit_ is not None else (width - 1, height - 1)
        )
        self.perfect: bool = perfect
        self.seed:    Optional[int] = seed
        self.rng:     random.Random = random.Random(seed)

        self.grid: list[list[int]] = []
        self.solution: list[str] = []
        self.pattern_cells: set[tuple[int, int]] = set()
        self._generated: bool = False

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate(self) -> None:
        """Run maze generation. Populates self.grid and self.solution."""
        self._init_grid()
        self._reserve_42()
        self._carve_dfs()
        self._enforce_borders()
        if not self.perfect:
            self._add_loops()
        self._fix_open_areas()
        self.solution = self._solve()
        self._generated = True

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _init_grid(self) -> None:
        """Initialise every cell with all four walls closed."""
        self.grid = [[0xF] * self.width for _ in range(self.height)]

    def _in_bounds(self, x: int, y: int) -> bool:
        """Return True if (x, y) is inside the maze."""
        return 0 <= x < self.width and 0 <= y < self.height

    def _carve_wall(self, x: int, y: int, direction: int) -> None:
        """Open the wall between (x, y) and its neighbour in direction."""
        nx: int = x + DELTA[direction][0]
        ny: int = y + DELTA[direction][1]
        self.grid[y][x] &= ~WALL_BIT[direction]
        self.grid[ny][nx] &= ~WALL_BIT[OPPOSITE[direction]]

    def _reserve_42(self) -> None:
        """Pre-mark pattern cells before DFS so the carver avoids them.

        Pattern cells remain 0xF throughout generation.
        Prints a warning if the maze is too small.
        """
        if self.width < _MIN_WIDTH or self.height < _MIN_HEIGHT:
            print(
                f"Warning: maze too small for '42' pattern "
                f"(need {_MIN_WIDTH}x{_MIN_HEIGHT}, "
                f"got {self.width}x{self.height})."
            )
            self.pattern_cells = set()
            return

        ox: int = self.width - _PATTERN_WIDTH - 2
        oy: int = self.height - _PATTERN_HEIGHT - 2
        self.pattern_cells = set()
        for dx, dy in _PATTERN_42_REL:
            cx, cy = ox + dx, oy + dy
            if self._in_bounds(cx, cy):
                self.pattern_cells.add((cx, cy))

    def _carve_dfs(self) -> None:
        """Iterative DFS spanning tree; skips pre-marked pattern cells."""
        visited: list[list[bool]] = [
            [False] * self.width for _ in range(self.height)
        ]
        for px, py in self.pattern_cells:
            visited[py][px] = True

        sx, sy = self.entry
        visited[sy][sx] = True
        stack: list[tuple[int, int]] = [(sx, sy)]

        while stack:
            cx, cy = stack[-1]
            dirs = [NORTH, EAST, SOUTH, WEST]
            self.rng.shuffle(dirs)
            moved: bool = False
            for d in dirs:
                nx: int = cx + DELTA[d][0]
                ny: int = cy + DELTA[d][1]
                if self._in_bounds(nx, ny) and not visited[ny][nx]:
                    self._carve_wall(cx, cy, d)
                    visited[ny][nx] = True
                    stack.append((nx, ny))
                    moved = True
                    break
            if not moved:
                stack.pop()

    def _enforce_borders(self) -> None:
        """Close all outer border walls; open entry and exit gaps."""
        for x in range(self.width):
            self.grid[0][x] |= WALL_BIT[NORTH]
            self.grid[self.height - 1][x] |= WALL_BIT[SOUTH]
        for y in range(self.height):
            self.grid[y][0] |= WALL_BIT[WEST]
            self.grid[y][self.width - 1] |= WALL_BIT[EAST]

        for coord in (self.entry, self.exit):
            cx, cy = coord
            if cy == 0:
                self.grid[cy][cx] &= ~WALL_BIT[NORTH]
            elif cy == self.height - 1:
                self.grid[cy][cx] &= ~WALL_BIT[SOUTH]
            elif cx == 0:
                self.grid[cy][cx] &= ~WALL_BIT[WEST]
            elif cx == self.width - 1:
                self.grid[cy][cx] &= ~WALL_BIT[EAST]

    def _add_loops(self) -> None:
        """Remove ~15% of internal non-pattern walls to create loops."""
        removals: int = max(1, (self.width * self.height) // 7)
        attempts: int = 0
        while removals > 0 and attempts < 10_000:
            attempts += 1
            if self.rng.random() < 0.5:
                x = self.rng.randint(0, self.width - 2)
                y = self.rng.randint(0, self.height - 1)
                d = EAST
            else:
                x = self.rng.randint(0, self.width - 1)
                y = self.rng.randint(0, self.height - 2)
                d = SOUTH
            nx2: int = x + DELTA[d][0]
            ny2: int = y + DELTA[d][1]
            in_pattern = (
                (x, y) in self.pattern_cells
                or (nx2, ny2) in self.pattern_cells
            )
            if in_pattern:
                continue
            if self.grid[y][x] & WALL_BIT[d]:
                self._carve_wall(x, y, d)
                removals -= 1

    def _fix_open_areas(self) -> None:
        """Close a wall in any 3x3 fully-open block to prevent wide corridors.
        """
        for y in range(self.height - 2):
            for x in range(self.width - 2):
                if self._is_open_3x3(x, y):
                    self.grid[y][x] |= WALL_BIT[EAST]
                    self.grid[y][x + 1] |= WALL_BIT[WEST]

    def _is_open_3x3(self, ox: int, oy: int) -> bool:
        """Return True if the 3x3 block at (ox, oy) has no internal walls."""
        for dy in range(3):
            for dx in range(3):
                cell = self.grid[oy + dy][ox + dx]
                if dx < 2 and (cell & WALL_BIT[EAST]):
                    return False
                if dy < 2 and (cell & WALL_BIT[SOUTH]):
                    return False
        return True

    # ------------------------------------------------------------------
    # BFS shortest path solver
    # ------------------------------------------------------------------

    def _solve(self) -> list[str]:
        """BFS shortest path from entry to exit.

        Returns:
            List of direction letters e.g. ['E', 'S', 'W'].
            Empty list if no path exists.
        """
        ex, ey = self.entry
        tx, ty = self.exit

        prev: dict[
            tuple[int, int],
            Optional[tuple[tuple[int, int], int]]
        ] = {(ex, ey): None}
        queue: deque[tuple[int, int]] = deque([(ex, ey)])

        while queue:
            cx, cy = queue.popleft()
            if (cx, cy) == (tx, ty):
                break
            for d in (NORTH, EAST, SOUTH, WEST):
                if self.grid[cy][cx] & WALL_BIT[d]:
                    continue
                nx: int = cx + DELTA[d][0]
                ny: int = cy + DELTA[d][1]
                if not self._in_bounds(nx, ny):
                    continue
                if (nx, ny) not in prev:
                    prev[(nx, ny)] = ((cx, cy), d)
                    queue.append((nx, ny))

        path: list[str] = []
        pos: tuple[int, int] = (tx, ty)
        while prev.get(pos) is not None:
            info = prev[pos]
            assert info is not None
            parent, d = info
            path.append(DIR_LETTER[d])
            pos = parent
        path.reverse()
        return path
