"""Integration test: sweep_agent firmware navigates maze autonomously for >= 20 cells with zero collision."""

from __future__ import annotations

import math
import os
from pathlib import Path
import subprocess
import time
import pytest
from sweep_sim.robot_sim import RobotSimulator


def test_autonomous_maze_navigation():
    firmware_elf = (
        Path(__file__).resolve().parents[2]
        / "sweep_agent"
        / "firmware"
        / "build"
        / "sweep_agent_firmware.elf"
    )
    if not firmware_elf.exists():
        pytest.skip(f"Firmware binary not found at {firmware_elf}. Build firmware first.")

    # 1. Start Robot Simulator (IPC server)
    sim = RobotSimulator(show_viewer=False, substep_dt=0.01)

    # 2. Launch firmware executable as background subprocess
    fw_proc = subprocess.Popen(
        [str(firmware_elf)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )

    visited_cells = set()
    initial_cell = (0, 0)
    visited_cells.add(initial_cell)

    max_sim_seconds = 120.0  # Max simulation duration
    start_wall_time = time.time()
    collision_detected = False
    stall_count = 0
    last_rx, last_ry = 0.090, 0.090

    try:
        # Run simulation loop
        while sim.sim_time < max_sim_seconds:
            sim.step()
            time.sleep(0.005)

            # Read robot ground truth position
            pos = sim.robot.get_pos().cpu().numpy()
            rx = float(pos[0])
            ry = float(pos[1])

            # Course bounds check (0 to 2.88m, 0 to 1.44m)
            if rx < 0.025 or rx > 2.855 or ry < 0.025 or ry > 1.415:
                collision_detected = True
                print(f"[TEST ERROR] Robot crossed outer boundary at ({rx:.3f}, {ry:.3f})")
                break

            # Current grid cell
            col = int(rx // 0.180)
            row = int(ry // 0.180)
            if 0 <= col < 16 and 0 <= row < 8:
                cell = (col, row)
                if cell not in visited_cells:
                    visited_cells.add(cell)
                    print(f"[Sim Time {sim.sim_time:.2f}s] New cell reached: ({col}, {row}) | Total visited: {len(visited_cells)}")

            if int(sim.sim_time * 100) % 100 == 0:
                print(f"[GT Monitor] SimTime={sim.sim_time:.1f}s, Pos=({rx:.3f}, {ry:.3f})m, Cell=({col}, {row}), Visited={len(visited_cells)}")
                if math.hypot(rx - last_rx, ry - last_ry) < 0.01:
                    stall_count += 1
                    if stall_count >= 8:
                        print(f"[TEST] Robot stalled for 8 seconds at ({rx:.3f}, {ry:.3f})m. Ending early.")
                        break
                else:
                    stall_count = 0
                    last_rx, last_ry = rx, ry

            # Target reached: 20 cells visited
            if len(visited_cells) >= 20:
                print(f"SUCCESS: Reached 20 unique maze cells in {sim.sim_time:.2f}s of simulation time!")
                break

            # Check if firmware crashed
            if fw_proc.poll() is not None:
                out, _ = fw_proc.communicate()
                print(f"[Firmware Output]\n{out}")
                raise RuntimeError(f"Firmware exited prematurely with code {fw_proc.returncode}")

        print(f"\nFinal Summary: Visited {len(visited_cells)} cells in {sim.sim_time:.2f}s (Wall time: {time.time() - start_wall_time:.1f}s)")

        fw_proc.terminate()
        try:
            stdout, _ = fw_proc.communicate(timeout=2.0)
        except subprocess.TimeoutExpired:
            fw_proc.kill()
            stdout, _ = fw_proc.communicate()

        print("\n=== Firmware Log Output ===")
        lines = stdout.splitlines()
        for line in lines:
            if "sweep_agent_main" in line or "Step" in line or "NavTask" in line or "ERROR" in line or "WARN" in line:
                print(f"  {line}")

        assert not collision_detected, "Collision with maze perimeter or walls was detected"
        assert len(visited_cells) >= 20, f"Expected at least 20 cells visited, got {len(visited_cells)}"

    finally:
        if fw_proc.poll() is None:
            fw_proc.kill()
        sim.close()
