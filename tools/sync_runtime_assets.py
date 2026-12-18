#!/usr/bin/env python3
"""Synchronize repository-owned runtime assets into the installable Python package."""
from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "backend" / "medikristal" / "_assets"


def sync_file(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def main() -> None:
    sync_file(ROOT / "examples" / "pathology-synthetic.json", ROOT / "frontend" / "pathology-synthetic.json")
    for name in ("domain.schema.json", "openapi.json", "traceability.json"):
        sync_file(ROOT / "contracts" / name, DEST / "contracts" / name)
    for source in sorted((ROOT / "frontend").rglob("*")):
        if source.is_file():
            sync_file(source, DEST / "frontend" / source.relative_to(ROOT / "frontend"))
    print("runtime assets synchronized")


if __name__ == "__main__":
    main()
