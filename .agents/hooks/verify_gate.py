#!/usr/bin/env python3
"""Stop verification gate hook for RoboSweep 2027 (sweep-chan).

Acts as the Loop completion gate before the agent stops:
1. CAD SSOT symlink integrity under simulation/assets/{sweep-agent,sweep-eye}/
2. Contract sync check when common/protocol/ has one-sided C or Python changes
3. Freshness & pass check against .agents/state/last_verify.json when code/graph files changed
4. Infinite-loop prevention via continuationActive / executionNum checks
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

CODE_EXTENSIONS = {
    ".c", ".cc", ".cpp", ".h", ".hpp",
    ".py", ".yaml", ".yml", ".xml", ".ini", ".cmake",
}


def _emit(payload: dict[str, Any]) -> None:
    json.dump(payload, sys.stdout, ensure_ascii=False)
    sys.stdout.write("\n")


def _get_changed_paths(repo_root: Path) -> list[str]:
    try:
        res = subprocess.run(
            ["git", "status", "--porcelain", "-uall"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
    except Exception:
        return []
    if res.returncode != 0 or not res.stdout:
        return []
    paths: list[str] = []
    for line in res.stdout.splitlines():
        if len(line) < 4:
            continue
        p = line[3:].strip().split(" -> ")[-1].strip('"')
        if p and not p.startswith(".agents/state/"):
            paths.append(p)
    return sorted(set(paths))


def _compute_fingerprint(repo_root: Path, changed_paths: list[str]) -> tuple[str, list[str]]:
    code_files: list[str] = []
    h = hashlib.sha256()
    for rel in changed_paths:
        p = repo_root / rel
        if p.suffix.lower() not in CODE_EXTENSIONS:
            continue
        code_files.append(rel)
        h.update(rel.encode("utf-8"))
        if p.is_file():
            try:
                h.update(p.read_bytes())
            except OSError:
                h.update(b"<unreadable>")
        else:
            h.update(b"<missing>")
    return h.hexdigest()[:16], code_files


def _check_cad_symlinks(repo_root: Path) -> list[str]:
    issues: list[str] = []
    for robot in ("sweep-agent", "sweep-eye"):
        asset_dir = repo_root / "simulation" / "assets" / robot
        if not asset_dir.is_dir():
            continue
        for entry in sorted(asset_dir.iterdir()):
            if entry.name == ".gitkeep" or entry.name.startswith(".~"):
                continue
            if not entry.is_symlink():
                issues.append(
                    f"`simulation/assets/{robot}/{entry.name}` がシンボリックリンクではなく実体ファイルになっています "
                    f"(SSOT違反: `robots/{robot}/cad/` への相対リンクにしてください)。"
                )
                continue
            target = os.readlink(entry)
            if os.path.isabs(target):
                issues.append(
                    f"`simulation/assets/{robot}/{entry.name}` が絶対パスリンク (`{target}`) になっています。"
                    "相対シンボリックリンクに修正してください。"
                )
    return issues


def _check_protocol_sync(changed_paths: list[str]) -> list[str]:
    c_changed = False
    py_changed = False
    for path in changed_paths:
        if not path.startswith("common/protocol/"):
            continue
        if path.endswith((".h", ".hpp", ".c", ".cpp")):
            c_changed = True
        elif path.endswith(".py"):
            py_changed = True

    if c_changed != py_changed:
        side = "C/C++" if c_changed else "Python"
        other = "Python" if c_changed else "C/C++"
        return [
            f"`common/protocol/` で {side} 側のみ変更されています。"
            f"{other} 側の定義・テストも同期更新し、79B固定長・CRC16整合を確認してください (common/protocol/AGENTS.md)。"
        ]
    return []


def _check_verify_state(repo_root: Path, changed_paths: list[str]) -> list[str]:
    fingerprint, code_files = _compute_fingerprint(repo_root, changed_paths)
    if not code_files:
        return []

    state_file = repo_root / ".agents" / "state" / "last_verify.json"
    if not state_file.is_file():
        return [
            f"コード/グラフファイル ({len(code_files)}件) に未検証の変更があります。"
            "完了前に `make loop`（または `make verify`）を実行して検証を通してください。"
        ]

    try:
        state = json.loads(state_file.read_text(encoding="utf-8"))
    except Exception:
        return ["`.agents/state/last_verify.json` の読み込みに失敗しました。`make loop` を再実行してください。"]

    if not state.get("passed", False):
        return [
            "直近の検証 (`last_verify.json`) が FAIL 状態です。エラーを修正して `make loop` を通過させてください。"
        ]

    if state.get("fingerprint") != fingerprint:
        return [
            "直近の検証後にコード/グラフファイルが再変更されています。`make loop` を再実行して最新状態を検証してください。"
        ]

    return []


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except Exception:
        _emit({"decision": "allow"})
        return 0

    # Never block on errors, cancellations, or repeated continuation (avoid infinite loops)
    termination_reason = str(data.get("terminationReason") or "")
    continuation_active = bool(data.get("continuationActive", False))
    execution_num = int(data.get("executionNum", 0) or 0)
    if termination_reason != "NO_TOOL_CALL" or continuation_active or execution_num >= 1:
        _emit({"decision": "allow"})
        return 0

    workspace_paths = data.get("workspacePaths") or []
    cwd = str(data.get("cwd") or (workspace_paths[0] if workspace_paths else "."))
    repo_root = Path(cwd)
    changed_paths = _get_changed_paths(repo_root)

    issues: list[str] = []
    issues.extend(_check_cad_symlinks(repo_root))
    issues.extend(_check_protocol_sync(changed_paths))
    issues.extend(_check_verify_state(repo_root, changed_paths))

    if issues:
        reason = "[verify-gate] 完了前チェックで不整合または未検証の変更を検出しました:\n" + "\n".join(
            f"- {item}" for item in issues
        )
        _emit({"decision": "continue", "reason": reason})
        return 0

    _emit({"decision": "allow"})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
