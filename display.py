"""Terminal ASCII renderer and interactive display for the maze."""

import sys

from generator import (
    MazeGenerator,
    NORTH, EAST, SOUTH, WEST,
    WALL_BIT, DELTA, DIR_LETTER,
)

RESET = "\033[0m"


def _ansi(code: str) -> str:
    """Return ANSI escape if stdout is a real terminal, else empty string."""
    return code if sys.stdout.isatty() else ""


COLOUR_PRESETS: list[tuple[str, str]] = [
    ("\033[34m", "\033[0m"),   # blue
    ("\033[32m", "\033[0m"),   # green
    ("\033[33m", "\033[0m"),   # yellow
    ("\033[35m", "\033[0m"),   # magenta
    ("\033[36m", "\033[0m"),   # cyan
    ("\033[31m", "\033[0m"),   # red
]


def render(
    gen: MazeGenerator,
    show_solution: bool = False,
    colour_idx: int = 0,
    solution_colour: int | None = None,
    highlight_42: bool = False,
) -> None:
    """Render the maze to stdout using ASCII box-drawing characters.

    Args:
        gen:             A generated MazeGenerator instance.
        show_solution:   Highlight the shortest path when True.
        colour_idx:      Index into COLOUR_PRESETS for wall colour.
        solution_colour: Separate colour index for the solution path.
        highlight_42:    If True, mark '42' pattern cells with a distinct
                         colour.
    """
    wall_on, wall_off = COLOUR_PRESETS[colour_idx % len(COLOUR_PRESETS)]

    if solution_colour is None:
        sol_idx = (colour_idx + 1) % len(COLOUR_PRESETS)
    else:
        sol_idx = solution_colour % len(COLOUR_PRESETS)
    sol_on, sol_off = COLOUR_PRESETS[sol_idx]

    forty_two_on = _ansi("\033[43m\033[30m")
    forty_two_off = _ansi(RESET)

    solution_cells: set[tuple[int, int]] = set()
    if show_solution:
        cx, cy = gen.entry
        solution_cells.add((cx, cy))
        rev = {v: k for k, v in DIR_LETTER.items()}
        for letter in gen.solution:
            d = rev[letter]
            cx += DELTA[d][0]
            cy += DELTA[d][1]
            solution_cells.add((cx, cy))

    forty_two_cells: set[tuple[int, int]] = set()
    if highlight_42:
        forty_two_cells = gen.pattern_cells

    w, h = gen.width, gen.height
    ex, ey = gen.entry
    xx, xy = gen.exit

    def wall_char(ch: str) -> str:
        return _ansi(wall_on) + ch + _ansi(wall_off)

    def cell_char(x: int, y: int) -> str:
        if (x, y) == (ex, ey):
            return _ansi("\033[92m") + "S" + _ansi(RESET)
        if (x, y) == (xx, xy):
            return _ansi("\033[91m") + "E" + _ansi(RESET)
        if (x, y) in forty_two_cells:
            return forty_two_on + "\u2588" + forty_two_off
        if show_solution and (x, y) in solution_cells:
            return _ansi(sol_on) + "\u00b7" + _ansi(sol_off)
        return " "

    lines: list[str] = []

    top = wall_char("\u250c")
    for x in range(w):
        has_north = gen.grid[0][x] & WALL_BIT[NORTH]
        top += wall_char("\u2500\u2500\u2500") if has_north else "   "
        top += wall_char("\u252c") if x < w - 1 else wall_char("\u2510")
    lines.append(top)

    for y in range(h):
        row = ""
        for x in range(w):
            has_west = gen.grid[y][x] & WALL_BIT[WEST]
            row += wall_char("\u2502") if has_west else " "
            row += f" {cell_char(x, y)} "
        has_east = gen.grid[y][w - 1] & WALL_BIT[EAST]
        row += wall_char("\u2502") if has_east else " "
        lines.append(row)

        if y < h - 1:
            sep = wall_char("\u251c")
            for x in range(w):
                has_south = gen.grid[y][x] & WALL_BIT[SOUTH]
                sep += wall_char("\u2500\u2500\u2500") if has_south else "   "
                junction = "\u253c" if x < w - 1 else "\u2524"
                sep += wall_char(junction)
            lines.append(sep)

    bot = wall_char("\u2514")
    for x in range(w):
        has_south = gen.grid[h - 1][x] & WALL_BIT[SOUTH]
        bot += wall_char("\u2500\u2500\u2500") if has_south else "   "
        bot += wall_char("\u2534") if x < w - 1 else wall_char("\u2518")
    lines.append(bot)

    print("\n".join(lines))


def interactive_loop(gen: MazeGenerator) -> None:
    """Run the interactive display loop.

    Keybindings (press Enter after each):
        r  - Re-generate a new maze (same config, new random seed).
        p  - Toggle solution path display.
        c  - Cycle wall colours.
        4  - Toggle '42' pattern highlight.
        q  - Quit.

    Args:
        gen: Initial MazeGenerator instance (already generated).
    """
    show_solution = False
    colour_idx = 0
    highlight_42 = False
    current_gen = gen

    def redraw() -> None:
        print("\033[2J\033[H", end="")
        render(
            current_gen,
            show_solution=show_solution,
            colour_idx=colour_idx,
            highlight_42=highlight_42,
        )
        print(
            "\n[r] regenerate  [p] toggle path  "
            "[c] cycle colours  [4] highlight 42  [q] quit"
        )

    redraw()

    while True:
        try:
            cmd = input("> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break

        if cmd == "q":
            print("Goodbye.")
            break
        elif cmd == "r":
            import random as _random
            new_seed = _random.randint(0, 2 ** 31)
            new_gen = MazeGenerator(
                width=current_gen.width,
                height=current_gen.height,
                entry=current_gen.entry,
                exit_=current_gen.exit,
                perfect=current_gen.perfect,
                seed=new_seed,
            )
            new_gen.generate()
            current_gen = new_gen
            redraw()
        elif cmd == "p":
            show_solution = not show_solution
            redraw()
        elif cmd == "c":
            colour_idx = (colour_idx + 1) % len(COLOUR_PRESETS)
            redraw()
        elif cmd == "4":
            highlight_42 = not highlight_42
            redraw()
        else:
            print("Unknown command. Use r / p / c / 4 / q.")
