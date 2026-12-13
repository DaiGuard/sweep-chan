#!/usr/bin/env python3
"""Verify CAD SSOT relative symlinks under simulation/assets/."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def find_repo_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / ".git").exists():
            return parent
    return Path.cwd()


def check_links(repo_root: Path) -> tuple[int, list[str], list[str]]:
    ok_lines: list[str] = []
    err_lines: list[str] = []
    warn_lines: list[str] = []

    for robot in ("sweep-agent", "sweep-eye"):
        asset_dir = repo_root / "simulation" / "assets" / robot
        if not asset_dir.is_dir():
            err_lines.append(f"[FAIL] Missing directory: {asset_dir.relative_to(repo_root)}")
            continue
        for entry in sorted(asset_dir.iterdir()):
            if entry.name == ".gitkeep" or entry.name.startswith(".~"):
                continue
            rel = entry.relative_to(repo_root).as_posix()
            if not entry.is_symlink():
                err_lines.append(
                    f"[FAIL] {rel} is a regular file/dir (expected relative symlink to robots/{robot}/cad/)"
                )
                continue
            target = os.readlink(entry)
            if os.path.isabs(target):
                err_lines.append(f"[FAIL] {rel} uses absolute symlink target: {target}")
                continue
            resolved = (entry.parent / target).resolve()
            if not resolved.exists():
                warn_lines.append(
                    f"[WARN] {rel} -> {target} (target not exported yet)"
                )
            else:
                ok_lines.append(f"[OK]   {rel} -> {target}")

    for line in ok_lines:
        print(line)
    for line in warn_lines:
        print(line)
    for line in err_lines:
        print(line)

    return (1 if err_lines else 0), warn_lines, err_lines


def main() -> int:
    repo_root = find_repo_root()
    code, warns, errs = check_links(repo_root)
    print(f"\nSummary: {len(errs)} error(s), {len(warns)} warning(s)")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
