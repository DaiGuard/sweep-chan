#!/usr/bin/env python3
"""PreToolUse safety guard hook for RoboSweep 2027 (sweep-chan).

Enforces workspace permission rules from AGENTS.md:
- Requires explicit user approval (force_ask) for:
  * Direct commits/merges/rebases on main branch
  * Remote git push and PR creation/merge
  * Package / dependency installation (uv add, pip install, pio pkg install, apt, sudo, etc.)
  * Hardware flashing / upload (pio run -t upload, idf.py flash, esptool)
  * Destructive commands (rm -rf, git reset --hard, git clean -f, git push --force)
  * File writes outside the workspace and artifact directories
- Blocks (deny) direct writes to symlinked CAD asset directories under simulation/assets/.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any


def _emit(payload: dict[str, Any]) -> None:
    json.dump(payload, sys.stdout, ensure_ascii=False)
    sys.stdout.write("\n")


def _get_git_branch(cwd: str) -> str:
    try:
        res = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        if res.returncode == 0:
            return res.stdout.strip()
    except Exception:
        pass
    return ""


def _check_run_command(command: str, cwd: str) -> dict[str, Any]:
    cmd = command.strip()
    if not cmd:
        return {"decision": "allow"}

    # 1. Destructive operations
    destructive_patterns: list[tuple[str, str]] = [
        (r"(?:^|[;&|]\s*)rm\s+-[a-zA-Z]*[rR][a-zA-Z]*f|(?:^|[;&|]\s*)rm\s+-[a-zA-Z]*f[a-zA-Z]*[rR]", "破壊的な再帰強制削除 (rm -rf) はユーザー承認が必要です。"),
        (r"\bgit\s+reset\s+--hard\b", "履歴破壊操作 (git reset --hard) はユーザー承認が必要です。"),
        (r"\bgit\s+clean\s+-[a-zA-Z]*f", "未追跡ファイルの強制削除 (git clean -f) はユーザー承認が必要です。"),
        (r"\bgit\s+push\b[^\n]*(?:--force|-f\b|--force-with-lease)", "強制プッシュ (git push --force) はユーザー承認が必要です。"),
    ]
    for pattern, reason in destructive_patterns:
        if re.search(pattern, cmd):
            return {"decision": "force_ask", "reason": f"[safety-guard] {reason}"}

    # 2. Remote repository / external publish operations
    remote_patterns: list[tuple[str, str]] = [
        (r"\bgit\s+push\b", "リモートへの git push はユーザー承認が必要です (AGENTS.md 4.2)。"),
        (r"\bgh\s+pr\s+(?:create|merge)\b", "PR 作成・マージはユーザー承認が必要です (AGENTS.md 4.2)。"),
    ]
    for pattern, reason in remote_patterns:
        if re.search(pattern, cmd):
            return {"decision": "force_ask", "reason": f"[safety-guard] {reason}"}

    # 3. Direct mutations on main branch
    branch = _get_git_branch(cwd)
    if branch == "main":
        main_mutation_patterns: list[tuple[str, str]] = [
            (r"\bgit\s+commit\b", "main ブランチへの直接 git commit はユーザー承認が必要です。先に作業ブランチを作成してください (AGENTS.md 4.2)。"),
            (r"\bgit\s+merge\b", "main ブランチへの git merge はユーザー承認が必要です (AGENTS.md 4.2)。"),
            (r"\bgit\s+rebase\b", "main ブランチでの git rebase はユーザー承認が必要です (AGENTS.md 4.2)。"),
            (r"\bgit\s+cherry-pick\b", "main ブランチへの git cherry-pick はユーザー承認が必要です (AGENTS.md 4.2)。"),
        ]
        for pattern, reason in main_mutation_patterns:
            if re.search(pattern, cmd):
                return {"decision": "force_ask", "reason": f"[safety-guard] {reason}"}

    # 4. Hardware flashing / upload
    hw_patterns: list[tuple[str, str]] = [
        (r"\bpio\s+run\b[^\n]*(?:-t\s*upload|--target(?:=|\s+)upload)", "実機マイコンへの書き込み (pio run -t upload) はユーザー承認が必要です (AGENTS.md 4.2)。"),
        (r"\bidf\.py\b[^\n]*\bflash\b", "実機マイコンへの書き込み (idf.py flash) はユーザー承認が必要です (AGENTS.md 4.2)。"),
        (r"\besptool(?:\.py)?\b[^\n]*\bwrite_flash\b", "実機マイコンへの書き込み (esptool write_flash) はユーザー承認が必要です (AGENTS.md 4.2)。"),
    ]
    for pattern, reason in hw_patterns:
        if re.search(pattern, cmd):
            return {"decision": "force_ask", "reason": f"[safety-guard] {reason}"}

    # 5. Package / dependency / system installation
    pkg_patterns: list[tuple[str, str]] = [
        (r"\buv\s+add\b", "依存パッケージ追加 (uv add) はユーザー承認が必要です (AGENTS.md 4.2)。"),
        (r"\buv\s+pip\s+install\b", "依存パッケージ導入 (uv pip install) はユーザー承認が必要です (AGENTS.md 4.2)。"),
        (r"\bpip3?\s+install\b", "依存パッケージ導入 (pip install) はユーザー承認が必要です (AGENTS.md 4.2)。"),
        (r"\bpio\s+pkg\s+install\b", "PlatformIO パッケージ導入 (pio pkg install) はユーザー承認が必要です (AGENTS.md 4.2)。"),
        (r"\bidf\.py\s+add-dependency\b", "ESP-IDF 依存追加 (idf.py add-dependency) はユーザー承認が必要です (AGENTS.md 4.2)。"),
        (r"(?:^|[;&|]\s*)(?:sudo\s+)?apt(?:-get)?\s+(?:install|remove|purge|upgrade)\b", "システムパッケージ変更 (apt) はユーザー承認が必要です (AGENTS.md 4.2)。"),
        (r"(?:^|[;&|]\s*)sudo\b", "管理者権限コマンド (sudo) の実行はユーザー承認が必要です (AGENTS.md 4.2)。"),
    ]
    for pattern, reason in pkg_patterns:
        if re.search(pattern, cmd):
            return {"decision": "force_ask", "reason": f"[safety-guard] {reason}"}

    return {"decision": "allow"}


def _is_within(target: Path, root: Path) -> bool:
    try:
        target.relative_to(root)
        return True
    except ValueError:
        return False


def _check_file_write(
    raw_path: str,
    workspace_paths: list[str],
    artifact_dir: str,
) -> dict[str, Any]:
    if not raw_path:
        return {"decision": "allow"}

    # Use abspath (not resolve) to detect writes targeting symlink paths directly
    abs_path = Path(os.path.abspath(raw_path))
    norm_str = abs_path.as_posix()

    # 1. Protect CAD symlink SSOT directories under simulation/assets/
    for robot in ("sweep-agent", "sweep-eye"):
        marker = f"/simulation/assets/{robot}/"
        if marker in norm_str and not norm_str.endswith("/.gitkeep"):
            return {
                "decision": "deny",
                "reason": (
                    f"[safety-guard] simulation/assets/{robot}/ は robots/{robot}/cad/ への"
                    "相対シンボリックリンク参照用ディレクトリです (SSOT規約)。"
                    f"直接書き込みせず、実体の robots/{robot}/cad/ を編集してください。"
                ),
            }

    # 2. Check workspace / artifact boundary
    allowed_roots: list[Path] = []
    for wp in workspace_paths:
        if wp:
            allowed_roots.append(Path(os.path.abspath(wp)))
    if artifact_dir:
        allowed_roots.append(Path(os.path.abspath(artifact_dir)))

    if allowed_roots and not any(_is_within(abs_path, root) for root in allowed_roots):
        return {
            "decision": "force_ask",
            "reason": (
                f"[safety-guard] ワークスペース外 ({abs_path}) へのファイル変更は"
                "ユーザー承認が必要です (AGENTS.md 4.2)。"
            ),
        }

    return {"decision": "allow"}


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except Exception:
        _emit({"decision": "allow"})
        return 0

    tool_call = data.get("toolCall") or {}
    tool_name = str(tool_call.get("name") or "")
    args = tool_call.get("args") or {}
    cwd = str(data.get("cwd") or (data.get("workspacePaths") or ["."])[0])

    if tool_name == "run_command":
        cmd = str(args.get("CommandLine") or "")
        _emit(_check_run_command(cmd, cwd))
        return 0

    if tool_name in ("write_file", "edit_file"):
        path = str(args.get("Path") or "")
        workspace_paths = [str(p) for p in (data.get("workspacePaths") or [])]
        artifact_dir = str(data.get("artifactDirectoryPath") or "")
        _emit(_check_file_write(path, workspace_paths, artifact_dir))
        return 0

    _emit({"decision": "allow"})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
