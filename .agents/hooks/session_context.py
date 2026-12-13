#!/usr/bin/env python3
"""SessionStart context injector hook for RoboSweep 2027 (sweep-chan).

Injects a concise workspace snapshot at the start of a new conversation:
- Current Git branch (with reminder if on main)
- Dirty file count & affected domains
- Pointer to task/dependency graphs if present under docs/graph/
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any


def _emit(payload: dict[str, Any]) -> None:
    json.dump(payload, sys.stdout, ensure_ascii=False)
    sys.stdout.write("\n")


def _run_git(args: list[str], cwd: str) -> str:
    try:
        res = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        if res.returncode == 0:
            return res.stdout.rstrip("\r\n")
    except Exception:
        pass
    return ""


def _classify_domains(status_lines: list[str]) -> list[str]:
    domains: set[str] = set()
    for line in status_lines:
        if len(line) < 4:
            continue
        path = line[3:].strip().split(" -> ")[-1]
        if path.startswith("common/protocol/"):
            domains.add("common/protocol")
        elif path.startswith("robots/sweep-agent/"):
            domains.add("robots/sweep-agent")
        elif path.startswith("robots/sweep-eye/"):
            domains.add("robots/sweep-eye")
        elif path.startswith("simulation/"):
            domains.add("simulation")
        elif path.startswith(".agents/"):
            domains.add(".agents")
        elif path.startswith("docs/"):
            domains.add("docs")
        elif path == "AGENTS.md":
            domains.add("AGENTS.md")
    return sorted(domains)


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except Exception:
        _emit({})
        return 0

    workspace_paths = data.get("workspacePaths") or []
    cwd = str(data.get("cwd") or (workspace_paths[0] if workspace_paths else "."))
    repo_root = Path(cwd)

    branch = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], cwd) or "unknown"
    status_out = _run_git(["status", "--porcelain", "-uall"], cwd)
    status_lines = [line for line in status_out.splitlines() if line.strip()]
    domains = _classify_domains(status_lines)

    lines = [
        "[sweep-chan Session Context]",
        f"- Git branch: `{branch}`"
        + (
            " (注意: main ブランチ上です。コード変更をコミットする際は先に作業ブランチを作成してください)"
            if branch == "main"
            else ""
        ),
        f"- Uncommitted entries: {len(status_lines)}"
        + (f" (domains: {', '.join(domains)})" if domains else ""),
    ]

    # Graph integration: inject task DAG progress & ready tasks
    graph_cli = repo_root / ".agents" / "skills" / "graph-ops" / "scripts" / "graph_cli.py"
    tasks_yaml = repo_root / "docs" / "graph" / "tasks.yaml"
    if graph_cli.is_file() and tasks_yaml.is_file():
        try:
            res = subprocess.run(
                [sys.executable, str(graph_cli), "ready", "--json"],
                cwd=str(repo_root),
                capture_output=True,
                text=True,
                timeout=3,
                check=False,
            )
            if res.returncode == 0 and res.stdout.strip():
                summary = json.loads(res.stdout)
                lines.append(
                    f"- Task DAG progress: {summary.get('done', 0)}/{summary.get('total', 0)} done"
                )
                in_prog = summary.get("in_progress") or []
                if in_prog:
                    ip_str = ", ".join(f"{t['id']}({t['title']})" for t in in_prog[:3])
                    lines.append(f"- In progress: {ip_str}")
                ready = summary.get("ready") or []
                if ready:
                    rd_str = ", ".join(
                        f"{t['id']}({t['milestone']}/{t['owner']}: {t['title']})"
                        for t in ready[:4]
                    )
                    lines.append(f"- Ready next tasks: {rd_str}")
        except Exception:
            pass
    else:
        graph_dir = repo_root / "docs" / "graph"
        if graph_dir.is_dir():
            graph_files = sorted(p.name for p in graph_dir.iterdir() if p.is_file())
            if graph_files:
                lines.append(
                    f"- Graph definitions available in `docs/graph/`: {', '.join(graph_files)}"
                )

    _emit(
        {
            "injectSteps": [
                {
                    "systemMessage": {
                        "systemMessage": "\n".join(lines),
                    }
                }
            ]
        }
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
