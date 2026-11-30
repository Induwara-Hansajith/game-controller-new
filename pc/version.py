"""Single-source version loader for Pocket Controller PC components."""

from __future__ import annotations

import sys
from pathlib import Path


DEFAULT_VERSION = "0.1.0-beta.11"


def get_version() -> str:
    """Returns the application version read from the bundled or repository VERSION file."""
    candidates: list[Path] = []
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        candidates.append(Path(sys._MEIPASS) / "VERSION")
    here = Path(__file__).resolve().parent
    candidates.append(here / "VERSION")
    candidates.append(here.parent / "VERSION")

    for path in candidates:
        try:
            if path.is_file():
                text = path.read_text(encoding="utf-8").strip()
                if text:
                    return text
        except OSError:
            continue
    return DEFAULT_VERSION
