#!/usr/bin/env python3
"""Graph validator, query engine, and Mermaid renderer for sweep-chan."""

from __future__ import annotations

import argparse
import json
import sys
from collections import deque
from pathlib import Path
from typing import Any

import yaml

VALID_TASK_STATUSES = {"todo", "in_progress", "done", "blocked"}


def find_repo_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / ".git").exists():
            return parent
    return Path.cwd()


def load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a YAML mapping")
    return data


def detect_cycle(adj: dict[str, list[str]]) -> list[str] | None:
    state: dict[str, int] = {}  # 0=unvisited, 1=visiting, 2=visited
    stack: list[str] = []

    def dfs(node: str) -> list[str] | None:
        state[node] = 1
        stack.append(node)
        for nxt in adj.get(node, []):
            st = state.get(nxt, 0)
            if st == 1:
                idx = stack.index(nxt)
                return stack[idx:] + [nxt]
            if st == 0:
                cyc = dfs(nxt)
                if cyc:
                    return cyc
        stack.pop()
        state[node] = 2
        return None

    for n in adj:
        if state.get(n, 0) == 0:
            cyc = dfs(n)
            if cyc:
                return cyc
    return None


def validate_all(repo_root: Path) -> list[str]:
    errors: list[str] = []
    graph_dir = repo_root / "docs/graph"

    # 1. dependencies.yaml
    dep_path = graph_dir / "dependencies.yaml"
    if not dep_path.is_file():
        errors.append(f"Missing {dep_path.relative_to(repo_root)}")
        return errors
    deps = load_yaml(dep_path)
    nodes = deps.get("nodes") or []
    edges = deps.get("edges") or []

    node_ids: set[str] = set()
    for n in nodes:
        nid = n.get("id")
        if not nid:
            errors.append("dependencies.yaml: node missing id")
            continue
        if nid in node_ids:
            errors.append(f"dependencies.yaml: duplicate node id '{nid}'")
        node_ids.add(nid)
        npath = n.get("path")
        if npath and not (repo_root / npath).exists():
            errors.append(f"dependencies.yaml: node '{nid}' path does not exist: {npath}")

    dep_adj: dict[str, list[str]] = {nid: [] for nid in node_ids}
    for e in edges:
        src, dst = e.get("from"), e.get("to")
        if src not in node_ids:
            errors.append(f"dependencies.yaml: edge references unknown from='{src}'")
        if dst not in node_ids:
            errors.append(f"dependencies.yaml: edge references unknown to='{dst}'")
        if src in node_ids and dst in node_ids:
            dep_adj[src].append(dst)

    cyc = detect_cycle(dep_adj)
    if cyc:
        errors.append(f"dependencies.yaml: cycle detected: {' -> '.join(cyc)}")

    # 2. tasks.yaml
    task_path = graph_dir / "tasks.yaml"
    if not task_path.is_file():
        errors.append(f"Missing {task_path.relative_to(repo_root)}")
        return errors
    tasks_doc = load_yaml(task_path)
    milestone_ids = {m["id"] for m in (tasks_doc.get("milestones") or []) if "id" in m}
    tasks = tasks_doc.get("tasks") or []

    task_ids: set[str] = set()
    for t in tasks:
        tid = t.get("id")
        if not tid:
            errors.append("tasks.yaml: task missing id")
            continue
        if tid in task_ids:
            errors.append(f"tasks.yaml: duplicate task id '{tid}'")
        task_ids.add(tid)
        if t.get("milestone") not in milestone_ids:
            errors.append(f"tasks.yaml: task '{tid}' references unknown milestone '{t.get('milestone')}'")
        if t.get("status") not in VALID_TASK_STATUSES:
            errors.append(f"tasks.yaml: task '{tid}' has invalid status '{t.get('status')}'")

    task_adj: dict[str, list[str]] = {tid: [] for tid in task_ids}
    for t in tasks:
        tid = t.get("id")
        for dep in t.get("depends_on") or []:
            if dep not in task_ids:
                errors.append(f"tasks.yaml: task '{tid}' depends_on unknown task '{dep}'")
            else:
                task_adj[dep].append(tid)

    cyc = detect_cycle(task_adj)
    if cyc:
        errors.append(f"tasks.yaml: cycle detected: {' -> '.join(cyc)}")

    # 3. workflows.yaml
    wf_path = graph_dir / "workflows.yaml"
    if not wf_path.is_file():
        errors.append(f"Missing {wf_path.relative_to(repo_root)}")
        return errors
    wf_doc = load_yaml(wf_path)
    workflows = wf_doc.get("workflows") or []
    wf_ids: set[str] = set()
    skills_root = repo_root / ".agents/skills"

    for wf in workflows:
        wid = wf.get("id")
        if not wid:
            errors.append("workflows.yaml: workflow missing id")
            continue
        if wid in wf_ids:
            errors.append(f"workflows.yaml: duplicate workflow id '{wid}'")
        wf_ids.add(wid)
        steps = wf.get("steps") or []
        step_ids = {s.get("id") for s in steps if s.get("id")}
        for s in steps:
            sid = s.get("id")
            skill = s.get("skill")
            if skill and not (skills_root / skill / "SKILL.md").is_file():
                errors.append(f"workflows.yaml: {wid}.{sid} references missing skill '{skill}'")
            for nxt in s.get("next") or []:
                if nxt not in step_ids:
                    errors.append(f"workflows.yaml: {wid}.{sid} next references unknown step '{nxt}'")
            on_fail = s.get("on_fail")
            if on_fail and on_fail not in step_ids:
                errors.append(f"workflows.yaml: {wid}.{sid} on_fail references unknown step '{on_fail}'")

    return errors


def get_ready_summary(repo_root: Path) -> dict[str, Any]:
    tasks_doc = load_yaml(repo_root / "docs/graph/tasks.yaml")
    tasks = tasks_doc.get("tasks") or []
    by_id = {t["id"]: t for t in tasks}

    in_progress = [t for t in tasks if t.get("status") == "in_progress"]
    ready = [
        t
        for t in tasks
        if t.get("status") == "todo"
        and all(by_id.get(dep, {}).get("status") == "done" for dep in (t.get("depends_on") or []))
    ]
    done_count = sum(1 for t in tasks if t.get("status") == "done")
    return {
        "total": len(tasks),
        "done": done_count,
        "in_progress": in_progress,
        "ready": ready,
    }


def compute_impact(repo_root: Path, target: str) -> dict[str, Any]:
    deps = load_yaml(repo_root / "docs/graph/dependencies.yaml")
    nodes = {n["id"]: n for n in (deps.get("nodes") or [])}
    adj: dict[str, list[tuple[str, str]]] = {nid: [] for nid in nodes}
    for e in deps.get("edges") or []:
        adj[e["from"]].append((e["to"], e.get("relation", "depends")))

    norm_target = target.strip().lstrip("./")
    matched: list[str] = []
    if norm_target in nodes:
        matched = [norm_target]
    else:
        for nid, n in nodes.items():
            npath = str(n.get("path") or "").lstrip("./")
            if not npath:
                continue
            if norm_target == npath or norm_target.startswith(npath) or npath.startswith(norm_target):
                matched.append(nid)

    if not matched:
        return {"target": target, "matched": [], "downstream": [], "verify_scopes": []}

    visited: set[str] = set(matched)
    downstream: list[dict[str, str]] = []
    queue: deque[str] = deque(matched)
    while queue:
        cur = queue.popleft()
        for nxt, rel in adj.get(cur, []):
            if nxt not in visited:
                visited.add(nxt)
                queue.append(nxt)
                downstream.append(
                    {
                        "id": nxt,
                        "path": str(nodes[nxt].get("path") or ""),
                        "via": f"{cur} --({rel})--> {nxt}",
                        "verify_scope": str(nodes[nxt].get("verify_scope") or ""),
                    }
                )

    scopes = sorted(
        {str(nodes[nid].get("verify_scope")) for nid in visited if nodes[nid].get("verify_scope")}
    )
    return {
        "target": target,
        "matched": [
            {"id": nid, "path": str(nodes[nid].get("path") or "")} for nid in matched
        ],
        "downstream": downstream,
        "verify_scopes": scopes,
    }


def render_readme(repo_root: Path) -> Path:
    deps = load_yaml(repo_root / "docs/graph/dependencies.yaml")
    tasks_doc = load_yaml(repo_root / "docs/graph/tasks.yaml")
    wf_doc = load_yaml(repo_root / "docs/graph/workflows.yaml")

    nodes = deps.get("nodes") or []
    edges = deps.get("edges") or []
    milestones = {m["id"]: m["title"] for m in (tasks_doc.get("milestones") or [])}
    tasks = tasks_doc.get("tasks") or []
    workflows = wf_doc.get("workflows") or []

    status_icon = {
        "done": "✅",
        "in_progress": "🚧",
        "todo": "⬜",
        "blocked": "⛔",
    }

    lines: list[str] = [
        "# RoboSweep 2027 (`sweep-chan`) グラフ俯瞰（自動生成）",
        "",
        "> 本ファイルは `python3 .agents/skills/graph-ops/scripts/graph_cli.py render` により",
        "> `docs/graph/{dependencies,tasks,workflows}.yaml` から自動生成されます。直接編集せず YAML を更新してください。",
        "",
        "---",
        "",
        "## 1. 契約・アセット依存関係グラフ (`dependencies.yaml`)",
        "",
        "```mermaid",
        "flowchart LR",
    ]
    for n in nodes:
        label = f"{n['id']}\\n({n['path']})"
        lines.append(f'    {n["id"]}["{label}"]')
    for e in edges:
        lines.append(f'    {e["from"]} -->|"{e["relation"]}"| {e["to"]}')
    lines.extend(["```", "", "---", "", "## 2. マイルストーン別タスク DAG (`tasks.yaml`)", ""])

    lines.extend(["```mermaid", "flowchart TD"])
    for t in tasks:
        icon = status_icon.get(t["status"], "⬜")
        safe_title = str(t["title"]).replace('"', "'")
        lines.append(f'    {t["id"]}["{icon} {t["id"]}: {safe_title}"]')
    for t in tasks:
        for dep in t.get("depends_on") or []:
            lines.append(f"    {dep} --> {t['id']}")
    lines.extend(["```", ""])

    ready_info = get_ready_summary(repo_root)
    ready_ids = {t["id"] for t in ready_info["ready"]}
    lines.append(
        f"**進捗**: {ready_info['done']} / {ready_info['total']} 完了 | "
        f"**今すぐ着手可能 (Ready)**: {', '.join(sorted(ready_ids)) or 'なし'}"
    )
    lines.extend(
        [
            "",
            "| ID | MS | 状態 | 担当 | 依存 | タイトル | 検証Scope |",
            "| :--- | :---: | :---: | :--- | :--- | :--- | :---: |",
        ]
    )
    for t in tasks:
        icon = status_icon.get(t["status"], "⬜")
        st = f"{icon} `{t['status']}`" + (" **(READY)**" if t["id"] in ready_ids else "")
        deps_str = ", ".join(t.get("depends_on") or []) or "—"
        lines.append(
            f"| `{t['id']}` | `{t['milestone']}` | {st} | `{t['owner']}` | {deps_str} | {t['title']} | `{t['verify_scope']}` |"
        )

    lines.extend(["", "### マイルストーン定義", ""])
    for mid, mtitle in milestones.items():
        lines.append(f"- **`{mid}`**: {mtitle}")

    lines.extend(["", "---", "", "## 3. 実行ワークフロー一覧 (`workflows.yaml`)", ""])
    for wf in workflows:
        lines.append(f"### `{wf['id']}` — {wf['title']}")
        lines.append(f"- **トリガ**: {wf.get('trigger', '')}")
        step_chain = " → ".join(f"`{s['id']}` ({s.get('skill', '-')})" for s in (wf.get("steps") or []))
        lines.append(f"- **フロー**: {step_chain}")
        lines.append("")

    out_path = repo_root / "docs/graph/README.md"
    out_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description="sweep-chan graph CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("validate", help="Validate dependencies, tasks, and workflows graphs")

    p_ready = sub.add_parser("ready", help="Show ready and in-progress tasks")
    p_ready.add_argument("--json", action="store_true", dest="as_json", help="Output JSON")

    p_impact = sub.add_parser("impact", help="Compute downstream blast radius for a path or node ID")
    p_impact.add_argument("target", help="Node ID or relative file/directory path")
    p_impact.add_argument("--json", action="store_true", dest="as_json", help="Output JSON")

    sub.add_parser("render", help="Regenerate docs/graph/README.md")

    args = parser.parse_args()
    repo_root = find_repo_root()

    if args.cmd == "validate":
        errors = validate_all(repo_root)
        if errors:
            print("[FAIL] Graph validation failed:")
            for err in errors:
                print(f"  - {err}")
            return 1
        print("[OK] All graphs valid (dependencies.yaml, tasks.yaml, workflows.yaml)")
        return 0

    if args.cmd == "ready":
        summary = get_ready_summary(repo_root)
        if args.as_json:
            json.dump(summary, sys.stdout, ensure_ascii=False, indent=2)
            sys.stdout.write("\n")
            return 0
        print(f"Progress: {summary['done']}/{summary['total']} tasks done")
        if summary["in_progress"]:
            print("\nIn Progress:")
            for t in summary["in_progress"]:
                print(f"  - [{t['id']}] ({t['milestone']} / {t['owner']}) {t['title']}")
        print("\nReady to Start (all dependencies done):")
        if not summary["ready"]:
            print("  (none)")
        for t in summary["ready"]:
            print(f"  - [{t['id']}] ({t['milestone']} / {t['owner']} / scope={t['verify_scope']}) {t['title']}")
        return 0

    if args.cmd == "impact":
        result = compute_impact(repo_root, args.target)
        if args.as_json:
            json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
            sys.stdout.write("\n")
            return 0
        if not result["matched"]:
            print(f"No graph node matched '{args.target}'.")
            return 1
        print("Matched node(s):")
        for m in result["matched"]:
            print(f"  - {m['id']} ({m['path']})")
        print("\nDownstream impacted node(s):")
        if not result["downstream"]:
            print("  (none)")
        for d in result["downstream"]:
            print(f"  - {d['id']} ({d['path']})  [{d['via']}]")
        print("\nRecommended verify.py scopes:")
        print("  " + (", ".join(result["verify_scopes"]) or "(none)"))
        return 0

    if args.cmd == "render":
        out_path = render_readme(repo_root)
        print(f"[OK] Rendered {out_path.relative_to(repo_root)}")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
