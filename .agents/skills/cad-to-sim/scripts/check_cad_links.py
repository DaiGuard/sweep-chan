#!/usr/bin/env python3
"""Verify CAD SSOT relative symlinks, source/export presence, and export freshness."""

from __future__ import annotations

import os
import sys
from pathlib import Path

SSOT_MODELS = (
    ("sweep-agent", Path("robots/sweep-agent/cad"), "sweep-agent"),
    ("sweep-eye", Path("robots/sweep-eye/cad"), "sweep-eye"),
    ("field", Path("simulation/assets/field"), "field"),
)


def find_repo_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / ".git").exists():
            return parent
    return Path.cwd()


def _check_ssot_exports(
    repo_root: Path,
    ok_lines: list[str],
    warn_lines: list[str],
    err_lines: list[str],
) -> None:
    for label, rel_dir, stem in SSOT_MODELS:
        cad_dir = repo_root / rel_dir
        if not cad_dir.is_dir():
            err_lines.append(f"[FAIL] Missing CAD SSOT directory: {rel_dir.as_posix()}")
            continue

        sc_file = cad_dir / f"{stem}.sc"
        if not sc_file.is_file():
            warn_lines.append(f"[WARN] Missing SolidCraft source: {(rel_dir / f'{stem}.sc').as_posix()}")
            continue

        sc_mtime = sc_file.stat().st_mtime
        ok_lines.append(f"[OK]   SSOT source: {(rel_dir / f'{stem}.sc').as_posix()}")

        export_dir = cad_dir / "export"
        for ext in ("step", "stl"):
            exp_file = export_dir / f"{stem}.{ext}"
            rel_exp = (rel_dir / "export" / f"{stem}.{ext}").as_posix()
            if not exp_file.is_file():
                warn_lines.append(f"[WARN] Missing CAD export: {rel_exp}")
            elif exp_file.stat().st_mtime + 1.0 < sc_mtime:
                warn_lines.append(
                    f"[WARN] Stale CAD export: {rel_exp} is older than {stem}.sc (re-export via SolidCraft)"
                )
            else:
                ok_lines.append(f"[OK]   SSOT export: {rel_exp}")


def check_links(repo_root: Path) -> tuple[int, list[str], list[str]]:
    ok_lines: list[str] = []
    err_lines: list[str] = []
    warn_lines: list[str] = []

    # 1. Verify SolidCraft SSOT sources and exported .step/.stl freshness
    _check_ssot_exports(repo_root, ok_lines, warn_lines, err_lines)

    # 2. Verify relative symlinks under simulation/assets/{sweep-agent,sweep-eye}/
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

    # 3. Verify any symlinks placed directly under simulation/assets/field/ (e.g., field.stl -> export/field.stl)
    field_dir = repo_root / "simulation" / "assets" / "field"
    if field_dir.is_dir():
        for entry in sorted(field_dir.iterdir()):
            if not entry.is_symlink():
                continue
            rel = entry.relative_to(repo_root).as_posix()
            target = os.readlink(entry)
            if os.path.isabs(target):
                err_lines.append(f"[FAIL] {rel} uses absolute symlink target: {target}")
            elif not (entry.parent / target).resolve().exists():
                warn_lines.append(f"[WARN] {rel} -> {target} (target not exported yet)")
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
