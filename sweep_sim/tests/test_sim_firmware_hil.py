"""Hardware-in-the-Loop (HIL / SIL) integration test.

Runs Genesis RobotSimulator and native Linux firmware binary (sweep_agent_firmware.elf)
communicating over POSIX shared memory IPC.
"""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import time
import pytest
from sweep_sim.robot_sim import RobotSimulator


def test_sim_firmware_integration():
    elf_path = Path("/home/dai_guard/Workspaces/sweep-chan/sweep_agent/firmware/build/sweep_agent_firmware.elf")
    assert elf_path.exists(), f"Firmware binary not found at {elf_path}"

    # 1. Start Simulator (IPC Server)
    sim = RobotSimulator(show_viewer=False, substep_dt=0.01)

    # 2. Launch Firmware Binary as subprocess
    fw_proc = subprocess.Popen(
        [str(elf_path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )

    try:
        # 3. Advance simulation for 500 steps (5.0 seconds simulated time)
        # to allow the autonomous sequence (Forward 180mm -> Turn Left 90 deg -> Forward 180mm) to execute
        step_count = 0
        max_steps = 750
        initial_pos = sim.robot.get_pos().cpu().numpy()
        print(f"\nInitial robot position: ({initial_pos[0]:.3f}, {initial_pos[1]:.3f})")

        while step_count < max_steps:
            sim.step()
            step_count += 1
            if step_count % 100 == 0:
                cur_pos = sim.robot.get_pos().cpu().numpy()
                print(f"  [Step {step_count}/{max_steps}] Pose: ({cur_pos[0]:.3f}, {cur_pos[1]:.3f})")
            time.sleep(0.008)

        # 4. Check final robot state
        final_pos = sim.robot.get_pos().cpu().numpy()
        print(f"Final robot position after {max_steps} steps: ({final_pos[0]:.3f}, {final_pos[1]:.3f})")

        # Read firmware output first so logs are visible even on failure
        fw_proc.terminate()
        try:
            stdout, _ = fw_proc.communicate(timeout=2.0)
        except subprocess.TimeoutExpired:
            fw_proc.kill()
            stdout, _ = fw_proc.communicate()

        print("\n=== Firmware Log Output ===")
        for line in stdout.splitlines():
            if "sweep_agent_main" in line or "[AgentHAL]" in line or "[Motion]" in line:
                print(f"  {line}")

        # The robot started at (0.09, 0.09).
        # Moved forward (East) 180mm -> x approx 0.27
        # Turned left (North) 90 deg -> facing +Y
        # Moved forward 180mm -> y approx 0.27
        # Verify that robot moved significantly in both X and Y
        assert "Successfully connected to shared memory IPC" in stdout
        assert final_pos[0] > initial_pos[0] + 0.10, f"Robot did not move forward in X: {final_pos[0]}"
        assert final_pos[1] > initial_pos[1] + 0.05, f"Robot did not turn and move in Y: {final_pos[1]}"
        assert "Autonomous Motion Sequence Completed" in stdout or "Action 2: Turn Left" in stdout

    finally:
        if fw_proc.poll() is None:
            fw_proc.kill()
        sim.close()
