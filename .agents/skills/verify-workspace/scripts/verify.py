#!/usr/bin/env python3
"""Unified workspace diagnostics, Inner Loop runner, and verification harness for sweep-chan."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

TOOLS = [
    ("pio", "PlatformIO CLI (primary firmware build/test)"),
    ("uv", "Python environment & test runner"),
    ("python3", "Python 3 interpreter"),
    ("g++", "C++17 host compiler (protocol & host unit tests)"),
    ("cmake", "CMake build tool"),
    ("ninja", "Ninja build tool"),
    ("make", "Unified Makefile entrypoint"),
    ("kicad-cli", "KiCad ERC/DRC & export CLI"),
    ("solidcraft", "SolidCraft parametric 3D CAD desktop app (optional / MCAD)"),
    ("solidcraft-cli", "SolidCraft headless MCP / CLI (optional / MCAD)"),
    ("idf.py", "ESP-IDF CLI (optional / phase-in)"),
    ("qemu-system-xtensa", "QEMU Xtensa emulator (optional / phase-in)"),
    ("clang-format", "C/C++ formatter (optional)"),
    ("ruff", "Python linter/formatter (optional)"),
]

CODE_EXTENSIONS = {
    ".c", ".cc", ".cpp", ".h", ".hpp",
    ".py", ".yaml", ".yml", ".xml", ".ini", ".cmake",
}


def find_repo_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / ".git").exists():
            return parent
    return Path.cwd()


def run_cmd(cmd: list[str], cwd: Path, timeout: int = 120) -> tuple[int, str]:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    output = "\n".join(part for part in (proc.stdout.strip(), proc.stderr.strip()) if part)
    return proc.returncode, output


def get_changed_paths(repo_root: Path) -> list[str]:
    code, out = run_cmd(["git", "status", "--porcelain", "-uall"], repo_root, timeout=5)
    if code != 0 or not out:
        return []
    paths: list[str] = []
    for line in out.splitlines():
        if len(line) < 4:
            continue
        p = line[3:].strip().split(" -> ")[-1].strip('"')
        if p and not p.startswith(".agents/state/"):
            paths.append(p)
    return sorted(set(paths))


def compute_workspace_fingerprint(repo_root: Path) -> str:
    """Compute a fast deterministic hash of changed code/spec/graph files."""
    h = hashlib.sha256()
    for rel in get_changed_paths(repo_root):
        p = repo_root / rel
        if p.suffix.lower() not in CODE_EXTENSIONS:
            continue
        h.update(rel.encode("utf-8"))
        if p.is_file():
            try:
                h.update(p.read_bytes())
            except OSError:
                h.update(b"<unreadable>")
        else:
            h.update(b"<missing>")
    return h.hexdigest()[:16]


def resolve_changed_scopes(repo_root: Path) -> list[str]:
    changed = get_changed_paths(repo_root)
    scopes: set[str] = {"graph", "cad"}
    graph_cli = repo_root / ".agents/skills/graph-ops/scripts/graph_cli.py"

    for rel in changed:
        if rel.startswith("common/protocol/"):
            scopes.add("protocol")
        elif rel.startswith("robots/sweep-agent/cad/") or rel.startswith("robots/sweep-eye/cad/") or rel.startswith("simulation/assets/field/"):
            scopes.add("cad")
        elif rel.startswith("robots/sweep-agent/firmware/"):
            scopes.add("sweep-agent")
        elif rel.startswith("robots/sweep-agent/ecad/") or rel.startswith("robots/sweep-eye/ecad/"):
            scopes.add("ecad")
        elif rel.startswith("robots/sweep-eye/firmware/"):
            scopes.add("sweep-eye")
        elif rel.startswith("simulation/"):
            scopes.add("simulation")

        if graph_cli.is_file():
            code, out = run_cmd(
                [sys.executable, str(graph_cli), "impact", rel, "--json"],
                repo_root,
                timeout=5,
            )
            if code == 0 and out:
                try:
                    data = json.loads(out)
                    for sc in data.get("verify_scopes") or []:
                        scopes.add(sc)
                except Exception:
                    pass

    order = ["graph", "cad", "protocol", "sweep-agent", "sweep-eye", "simulation", "ecad"]
    return [s for s in order if s in scopes]


def run_doctor() -> int:
    print("=== sweep-chan Toolchain Doctor ===")
    for binary, desc in TOOLS:
        found = shutil.which(binary)
        status = f"OK   ({found})" if found else "MISS"
        print(f"  {binary:<20} {status:<45} # {desc}")
    return 0


def check_graph(repo_root: Path) -> tuple[str, str]:
    script = repo_root / ".agents/skills/graph-ops/scripts/graph_cli.py"
    if not (repo_root / "docs/graph/tasks.yaml").is_file():
        return "SKIP", "docs/graph/ not initialized yet."
    code, out = run_cmd([sys.executable, str(script), "validate"], repo_root)
    return ("PASS" if code == 0 else "FAIL"), out


def check_cad(repo_root: Path) -> tuple[str, str]:
    script = repo_root / ".agents/skills/cad-to-sim/scripts/check_cad_links.py"
    code, out = run_cmd([sys.executable, str(script)], repo_root)
    return ("PASS" if code == 0 else "FAIL"), out


def check_protocol(repo_root: Path) -> tuple[str, str]:
    proto_dir = repo_root / "common/protocol"
    cpp_tests = sorted((proto_dir / "tests").glob("test_*.cpp")) if (proto_dir / "tests").is_dir() else []
    py_tests = sorted((proto_dir / "tests").glob("test_*.py")) if (proto_dir / "tests").is_dir() else []

    if not cpp_tests and not py_tests:
        return "SKIP", "No protocol tests found under common/protocol/tests/ yet."

    logs: list[str] = []
    failed = False

    # 1. C++17 static_assert + host unit tests
    if cpp_tests:
        compiler = shutil.which("g++") or shutil.which("clang++")
        if not compiler:
            return "FAIL", "No C++ compiler (g++ / clang++) available for common/protocol C++ tests."
        with tempfile.TemporaryDirectory(prefix="sweep_proto_") as tmpdir:
            for cpp_file in cpp_tests:
                bin_path = Path(tmpdir) / cpp_file.stem
                build_cmd = [
                    compiler,
                    "-std=c++17",
                    "-Wall",
                    "-Wextra",
                    "-Werror",
                    f"-I{proto_dir / 'include'}",
                    str(cpp_file),
                    "-o",
                    str(bin_path),
                ]
                code, out = run_cmd(build_cmd, repo_root)
                if code != 0:
                    failed = True
                    logs.append(f"[FAIL] C++ compile {cpp_file.name}:\n{out}")
                    continue
                code, out = run_cmd([str(bin_path)], repo_root)
                if code != 0:
                    failed = True
                    logs.append(f"[FAIL] C++ run {cpp_file.name}:\n{out}")
                else:
                    logs.append(f"[OK] C++ {cpp_file.name}: {out or 'passed'}")

    # 2. Python contract & cross-language sync tests (stdlib unittest, zero external deps required)
    if py_tests:
        code, out = run_cmd(
            [
                sys.executable,
                "-m",
                "unittest",
                "discover",
                "-s",
                str(proto_dir / "tests"),
                "-p",
                "test_*.py",
                "-v",
            ],
            repo_root,
        )
        if code != 0:
            failed = True
            logs.append(f"[FAIL] Python protocol tests:\n{out}")
        else:
            logs.append(f"[OK] Python protocol tests passed ({len(py_tests)} file(s))")

    return ("FAIL" if failed else "PASS"), "\n".join(logs)


def check_sweep_agent(repo_root: Path) -> tuple[str, str]:
    fw_dir = repo_root / "robots/sweep-agent/firmware"
    if not (fw_dir / "platformio.ini").is_file():
        return "SKIP", "robots/sweep-agent/firmware/platformio.ini not initialized yet."
    if not shutil.which("pio"):
        return "FAIL", "pio (PlatformIO) is not installed."
    code, out = run_cmd(["pio", "run"], fw_dir)
    return ("PASS" if code == 0 else "FAIL"), out


def check_python_domain(repo_root: Path, rel_dir: str) -> tuple[str, str]:
    target_dir = repo_root / rel_dir
    tests = list(target_dir.rglob("test_*.py"))
    if not tests:
        return "SKIP", f"No Python test files found under {rel_dir}/ yet."
    if shutil.which("uv") and (repo_root / "pyproject.toml").is_file():
        code, out = run_cmd(["uv", "run", "pytest", str(target_dir)], repo_root)
        return ("PASS" if code == 0 else "FAIL"), out
    code, out = run_cmd(
        [sys.executable, "-m", "unittest", "discover", "-s", str(target_dir), "-p", "test_*.py", "-v"],
        repo_root,
    )
    return ("PASS" if code == 0 else "FAIL"), out


def check_ecad(repo_root: Path) -> tuple[str, str]:
    schematics = list((repo_root / "robots").rglob("*.kicad_sch"))
    pcbs = list((repo_root / "robots").rglob("*.kicad_pcb"))
    if not schematics and not pcbs:
        return "SKIP", "No KiCad schematic/PCB files found under robots/*/ecad/ yet."
    if not shutil.which("kicad-cli"):
        return "FAIL", "kicad-cli is not installed."
    logs: list[str] = []
    failed = False
    for sch in schematics:
        code, out = run_cmd(
            ["kicad-cli", "sch", "erc", "--exit-code-violations", str(sch)],
            repo_root,
        )
        logs.append(f"ERC {sch.relative_to(repo_root)}: exit={code}")
        if code != 0:
            failed = True
            logs.append(out)
    for pcb in pcbs:
        code, out = run_cmd(
            ["kicad-cli", "pcb", "drc", "--exit-code-violations", str(pcb)],
            repo_root,
        )
        logs.append(f"DRC {pcb.relative_to(repo_root)}: exit={code}")
        if code != 0:
            failed = True
            logs.append(out)
    return ("FAIL" if failed else "PASS"), "\n".join(logs)


def write_state_report(
    repo_root: Path,
    mode: str,
    scopes: list[str],
    results: dict[str, str],
    passed: bool,
) -> Path:
    state_dir = repo_root / ".agents/state"
    state_dir.mkdir(parents=True, exist_ok=True)
    report_path = state_dir / "last_verify.json"
    payload: dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "mode": mode,
        "fingerprint": compute_workspace_fingerprint(repo_root),
        "scopes": scopes,
        "results": results,
        "passed": passed,
    }
    report_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report_path


def main() -> int:
    parser = argparse.ArgumentParser(description="sweep-chan workspace verifier")
    parser.add_argument("--doctor", action="store_true", help="Check installed tools")
    parser.add_argument(
        "--changed",
        action="store_true",
        help="Auto-select verification scopes from git changes via dependency graph",
    )
    parser.add_argument(
        "--scope",
        choices=["all", "graph", "cad", "protocol", "sweep-agent", "sweep-eye", "simulation", "ecad"],
        default="all",
        help="Verification scope (ignored if --changed is set)",
    )
    parser.add_argument("--no-state", action="store_true", help="Do not write .agents/state/last_verify.json")
    args = parser.parse_args()

    if args.doctor:
        return run_doctor()

    repo_root = find_repo_root()
    check_map: dict[str, Callable[[], tuple[str, str]]] = {
        "graph": lambda: check_graph(repo_root),
        "cad": lambda: check_cad(repo_root),
        "protocol": lambda: check_protocol(repo_root),
        "sweep-agent": lambda: check_sweep_agent(repo_root),
        "sweep-eye": lambda: check_python_domain(repo_root, "robots/sweep-eye/firmware"),
        "simulation": lambda: check_python_domain(repo_root, "simulation"),
        "ecad": lambda: check_ecad(repo_root),
    }

    if args.changed:
        selected_names = resolve_changed_scopes(repo_root)
        mode = "changed"
    elif args.scope == "all":
        selected_names = list(check_map.keys())
        mode = "all"
    else:
        selected_names = [args.scope]
        mode = f"scope:{args.scope}"

    results: dict[str, str] = {}
    any_fail = False
    print(f"=== sweep-chan Workspace Verification (mode={mode}, scopes={','.join(selected_names)}) ===")
    for name in selected_names:
        status, detail = check_map[name]()
        results[name] = status
        print(f"\n[{status}] {name}")
        if detail:
            for line in detail.splitlines():
                print(f"  {line}")
        if status == "FAIL":
            any_fail = True

    if not args.no_state:
        report_path = write_state_report(repo_root, mode, selected_names, results, not any_fail)
        print(f"\nState recorded: {report_path.relative_to(repo_root)} (passed={not any_fail})")

    return 1 if any_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
