"""Antigravity dynamic workflow (`run_workflow`) for sweep-chan autonomous dev loop.

Usage with run_workflow tool:
    run_workflow(
        ScriptPath="/home/dai_guard/Workspaces/sweep-chan/.agents/workflows/dev_loop_workflow.py",
        Args={"task_id": "T003", "max_retries": 2},
        Description="Execute sweep-chan autonomous dev loop for a task",
    )
"""

import json
import subprocess
from pathlib import Path

repo = Path(WORKSPACES[0]) if WORKSPACES else Path.cwd()
task_id = args.get("task_id", "")
max_retries = int(args.get("max_retries", 2))

phase("1. Graph Discovery")
if not task_id:
    ready_out = subprocess.check_output(
        ["python3", ".agents/skills/graph-ops/scripts/graph_cli.py", "ready", "--json"],
        cwd=str(repo),
        text=True,
    )
    ready_tasks = json.loads(ready_out).get("ready") or []
    if not ready_tasks:
        log("No ready tasks found in docs/graph/tasks.yaml.")
        raise RuntimeError("No ready tasks available")
    task_id = ready_tasks[0]["id"]

log(f"Selected task: {task_id}")

phase("2. Implement & Inner Loop")
implementer = agent(
    (
        f"You are working on RoboSweep 2027 (sweep-chan) task {task_id}.\n"
        "Read docs/graph/tasks.yaml for the task's done_criteria, relevant docs/specs/, "
        "and domain AGENTS.md files. Follow the dev-loop skill strictly. "
        "Do NOT push, merge to main, flash hardware, or install packages without approval."
    ),
    role=f"Implement {task_id}",
)

impl_schema = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "changed_files": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["summary", "changed_files"],
}

impl_result = await implementer(
    f"Implement task {task_id} and ensure `make loop` passes.",
    schema=impl_schema,
)
log("Implementation summary:", impl_result["summary"])

passed = False
last_verify_output = ""
for attempt in range(1, max_retries + 2):
    phase(f"3. Verification Attempt {attempt}")
    proc = subprocess.run(
        ["make", "verify"],
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=False,
    )
    last_verify_output = (proc.stdout + "\n" + proc.stderr).strip()
    if proc.returncode == 0:
        passed = True
        log(f"Verification PASSED on attempt {attempt}")
        break
    log(f"Verification FAILED on attempt {attempt}")
    if attempt <= max_retries:
        impl_result = await implementer(
            f"`make verify` failed with:\n```\n{last_verify_output[-3000:]}\n```\n"
            "Fix the root cause and make sure `make loop` passes.",
            schema=impl_schema,
        )

del implementer

if not passed:
    raise RuntimeError(f"Task {task_id} failed verification after {max_retries + 1} attempts")

phase("4. Review & Graph Sync")
review = await agent(
    (
        f"Review the git diff for task {task_id} against docs/graph/tasks.yaml done_criteria "
        "and domain AGENTS.md invariants. Confirm whether all criteria are satisfied."
    ),
    schema={
        "type": "object",
        "properties": {
            "approved": {"type": "boolean"},
            "notes": {"type": "string"},
        },
        "required": ["approved", "notes"],
    },
    role=f"Review {task_id}",
)
log("Review result:", json.dumps(review, ensure_ascii=False))
{"task_id": task_id, "verified": passed, "review": review}
