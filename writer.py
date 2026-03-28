"""Write the maze to the hexadecimal output file format."""

from generator import MazeGenerator


def write_maze(gen: MazeGenerator, filepath: str) -> None:
    """Write maze data to *filepath* in the required hex format.

    Format:
        - One hex digit per cell (0-F), row by row, one row per line.
        - Empty line separator.
        - Entry coordinates: ``x,y``
        - Exit  coordinates: ``x,y``
        - Solution path: letters N/E/S/W joined without separator.
        - Every line ends with ``\\n``.

    Args:
        gen:      A fully generated MazeGenerator instance.
        filepath: Destination file path.

    Raises:
        OSError: If the file cannot be written.
    """
    ex, ey = gen.entry
    xx, xy = gen.exit
    solution_str = "".join(gen.solution) if gen.solution else ""

    with open(filepath, "w", encoding="utf-8") as fh:
        for row in gen.grid:
            fh.write("".join(format(cell, "X") for cell in row) + "\n")
        fh.write("\n")
        fh.write(f"{ex},{ey}\n")
        fh.write(f"{xx},{xy}\n")
        fh.write(solution_str + "\n")
