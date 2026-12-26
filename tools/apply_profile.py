#!/usr/bin/env python3
"""Apply only Sentrix's known low-memory keys to a Minecraft options.txt."""
from __future__ import annotations

import argparse
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parent.parent
PROFILE = ROOT / "profiles/4gb-options.txt"


def read_profile(path: Path) -> dict[str, str]:
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        key, value = line.split(":", 1)
        if key in values:
            raise ValueError(f"duplicate profile key: {key}")
        values[key] = value
    return values


def apply(path: Path) -> None:
    if not path.is_file():
        raise SystemExit(f"options.txt not found: {path}")
    values = read_profile(PROFILE)
    lines = path.read_text(encoding="utf-8").splitlines()
    seen = set()
    output = []
    for line in lines:
        key = line.split(":", 1)[0]
        if key in values:
            if key not in seen:
                output.append(f"{key}:{values[key]}")
                seen.add(key)
        else:
            output.append(line)
    missing = [key for key in values if key not in seen]
    backup = path.with_name(path.name + ".sentrix-backup")
    if not backup.exists():
        shutil.copy2(path, backup)
    path.write_text("\n".join(output) + "\n", encoding="utf-8")
    if missing:
        print("Skipped keys not present in this Minecraft version: " + ", ".join(missing))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("options", type=Path, help="path to the selected Minecraft instance's options.txt")
    args = parser.parse_args()
    apply(args.options)
    print(f"Applied Sentrix 4 GB profile to {args.options}")


if __name__ == "__main__":
    main()
