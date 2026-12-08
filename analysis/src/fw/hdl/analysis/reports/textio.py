"""Read a report file as text; `.gz` files are decompressed (dataset reports are stored so)."""
from __future__ import annotations

import gzip
from pathlib import Path


def read_text(path: str | Path) -> str:
    p = Path(path)
    if p.suffix == ".gz":
        with gzip.open(p, "rt") as f:
            return f.read()
    return p.read_text()
