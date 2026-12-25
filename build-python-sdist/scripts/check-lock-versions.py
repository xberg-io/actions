"""Fail when the sdist Cargo.lock pins a registry version the workspace Cargo.lock does not.

Usage: check-lock-versions.py <workspace Cargo.lock> <sdist Cargo.lock>

Only registry entries of the sdist lock are checked: its path members have no registry version,
and a workspace package it does not need is absent from it. A workspace member the sdist takes
from the registry is compared with the member's own version.
"""

# ~keep The lock is read line by line because `tomllib` needs Python 3.11, which registry mode does not require.

from __future__ import annotations

import re
import sys
from pathlib import Path

_FIELD = re.compile(r'^(name|version|source) = "(.*)"$')
_REGISTRY_SOURCES = ("registry+", "sparse+")


def packages(path: Path) -> list[dict[str, str]]:
    found: list[dict[str, str]] = []
    in_package = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("["):
            in_package = line == "[[package]]"
            if in_package:
                found.append({})
        elif in_package and (field := _FIELD.match(line)):
            found[-1][field.group(1)] = field.group(2)
    if not found:
        raise SystemExit(f"Error: no [[package]] entries in {path}")
    return found


def main(workspace_lock: Path, sdist_lock: Path) -> None:
    locked: dict[str, set[str]] = {}
    for package in packages(workspace_lock):
        locked.setdefault(package["name"], set()).add(package["version"])

    checked = 0
    differences = []
    for package in packages(sdist_lock):
        if not package.get("source", "").startswith(_REGISTRY_SOURCES):
            continue
        checked += 1
        name, version = package["name"], package["version"]
        versions = locked.get(name, set())
        if version not in versions:
            expected = ", ".join(sorted(versions)) or "no version"
            differences.append(f"  {name}: sdist locks {version}, workspace locks {expected}")

    if differences:
        print(f"Error: the sdist Cargo.lock differs from {workspace_lock}:", file=sys.stderr)
        print("\n".join(sorted(differences)), file=sys.stderr)
        raise SystemExit(1)
    print(f"Checked {checked} registry packages of the sdist Cargo.lock against {workspace_lock}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
