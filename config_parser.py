"""Configuration file parser for a_maze_ing.py."""

import os
from typing import Any


REQUIRED_KEYS: set[str] = {
    "WIDTH", "HEIGHT", "ENTRY", "EXIT", "OUTPUT_FILE", "PERFECT"
}


def parse_config(filepath: str) -> dict[str, Any]:
    """Parse a KEY=VALUE configuration file.

    Args:
        filepath: Path to the configuration file.

    Returns:
        Dictionary of parsed and validated configuration values.

    Raises:
        FileNotFoundError: If *filepath* does not exist.
        ValueError: If the configuration is invalid or incomplete.
    """
    if not os.path.isfile(filepath):
        raise FileNotFoundError(f"Configuration file not found: {filepath}")

    raw: dict[str, str] = {}

    with open(filepath, "r", encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, start=1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                raise ValueError(
                    f"Line {lineno}: invalid syntax '{line}'."
                    " Expected KEY=VALUE."
                )
            key, _, value = line.partition("=")
            key = key.strip().upper()
            value = value.strip()
            if not key:
                raise ValueError(f"Line {lineno}: empty key.")
            raw[key] = value

    missing = REQUIRED_KEYS - raw.keys()
    if missing:
        raise ValueError(
            f"Missing required keys: {', '.join(sorted(missing))}"
        )

    return _validate(raw)


def _parse_coord(raw_value: str, key: str) -> tuple[int, int]:
    """Parse 'x,y' string into (int, int).

    Args:
        raw_value: String like '0,0'.
        key: Config key name for error messages.

    Returns:
        Tuple (x, y).

    Raises:
        ValueError: On parse failure.
    """
    parts = raw_value.split(",")
    if len(parts) != 2:
        raise ValueError(f"'{key}' must be 'x,y', got '{raw_value}'.")
    try:
        return int(parts[0].strip()), int(parts[1].strip())
    except ValueError:
        raise ValueError(
            f"'{key}' coordinates must be integers, got '{raw_value}'."
        )


def _validate(raw: dict[str, str]) -> dict[str, Any]:
    """Validate and coerce raw string values.

    Args:
        raw: Raw key-value pairs from the config file.

    Returns:
        Validated configuration dictionary.

    Raises:
        ValueError: If any value is out of range or malformed.
    """
    cfg: dict[str, Any] = {}

    try:
        cfg["WIDTH"] = int(raw["WIDTH"])
        cfg["HEIGHT"] = int(raw["HEIGHT"])
    except ValueError:
        raise ValueError("WIDTH and HEIGHT must be integers.")

    if cfg["WIDTH"] < 3:
        raise ValueError(f"WIDTH must be >= 3, got {cfg['WIDTH']}.")
    if cfg["HEIGHT"] < 3:
        raise ValueError(f"HEIGHT must be >= 3, got {cfg['HEIGHT']}.")

    cfg["ENTRY"] = _parse_coord(raw["ENTRY"], "ENTRY")
    cfg["EXIT"] = _parse_coord(raw["EXIT"], "EXIT")

    ex, ey = cfg["ENTRY"]
    xx, xy = cfg["EXIT"]
    w, h = cfg["WIDTH"], cfg["HEIGHT"]

    for label, (cx, cy) in (("ENTRY", (ex, ey)), ("EXIT", (xx, xy))):
        if not (0 <= cx < w and 0 <= cy < h):
            raise ValueError(
                f"{label} ({cx},{cy}) is outside maze bounds ({w}×{h})."
            )

    if cfg["ENTRY"] == cfg["EXIT"]:
        raise ValueError("ENTRY and EXIT must be different cells.")

    perfect_str = raw["PERFECT"].strip().lower()
    if perfect_str not in ("true", "false", "1", "0", "yes", "no"):
        raise ValueError(f"PERFECT must be a boolean, got '{raw['PERFECT']}'.")
    cfg["PERFECT"] = perfect_str in ("true", "1", "yes")

    cfg["OUTPUT_FILE"] = raw["OUTPUT_FILE"].strip()
    if not cfg["OUTPUT_FILE"]:
        raise ValueError("OUTPUT_FILE must not be empty.")

    # Optional keys with defaults
    cfg["SEED"] = None
    if "SEED" in raw:
        try:
            cfg["SEED"] = int(raw["SEED"])
        except ValueError:
            raise ValueError(f"SEED must be an integer, got '{raw['SEED']}'.")

    cfg["ALGORITHM"] = raw.get("ALGORITHM", "dfs").lower()

    return cfg
