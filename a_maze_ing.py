"""
a_maze_ing.py - Main entry point for the 42 maze generator project.

Usage::

    python3 a_maze_ing.py config.txt
"""

import sys

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")

from config_parser import parse_config
from writer import write_maze
from display import interactive_loop
from generator import MazeGenerator


def main() -> int:
    """Run the maze generator.

    Returns:
        Exit code (0 = success, 1 = error).
    """
    if len(sys.argv) != 2:
        print("Usage: python3 a_maze_ing.py config.txt", file=sys.stderr)
        return 1

    config_path: str = sys.argv[1]

    try:
        cfg = parse_config(config_path)
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 1

    try:
        gen = MazeGenerator(
            width=cfg["WIDTH"],
            height=cfg["HEIGHT"],
            entry=cfg["ENTRY"],
            exit_=cfg["EXIT"],
            perfect=cfg["PERFECT"],
            seed=cfg["SEED"],
        )
        gen.generate()
    except ValueError as exc:
        print(f"Maze generation error: {exc}", file=sys.stderr)
        return 1

    try:
        write_maze(gen, cfg["OUTPUT_FILE"])
        print(f"Maze written to: {cfg['OUTPUT_FILE']}")
    except OSError as exc:
        print(f"Error writing output file: {exc}", file=sys.stderr)
        return 1

    print(
        f"Maze: {cfg['WIDTH']}x{cfg['HEIGHT']}  "
        f"Perfect: {cfg['PERFECT']}  "
        f"Seed: {cfg['SEED']}"
    )
    print(f"Entry: {cfg['ENTRY']}  Exit: {cfg['EXIT']}")
    print(f"Solution length: {len(gen.solution)} steps\n")

    interactive_loop(gen)

    return 0


if __name__ == "__main__":
    sys.exit(main())
