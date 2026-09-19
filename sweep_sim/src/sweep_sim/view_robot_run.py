"""Genesis 3D GUI Viewer for sweep_agent autonomous navigation."""

from __future__ import annotations

import argparse
import math
from pathlib import Path
import time
from sweep_sim.robot_sim import RobotSimulator


def main():
    parser = argparse.ArgumentParser(description="sweep_agent 3D Simulation Viewer")
    parser.add_argument("--fps", type=int, default=60, help="Target display FPS")
    parser.add_argument("--follow", action="store_true", help="Follow robot with camera")
    args = parser.parse_args()

    print("==========================================================")
    print(" sweep-chan Genesis 3D Navigation Viewer                  ")
    print(" Waiting for sweep_agent firmware to connect via IPC...   ")
    print("==========================================================")

    # Launch simulator with 3D GUI viewer enabled
    sim = RobotSimulator(show_viewer=True, substep_dt=0.01)

    dt = 1.0 / args.fps
    step_count = 0

    try:
        while True:
            t0 = time.time()

            # Advance physics simulation step
            sim.step()
            step_count += 1

            if args.follow and step_count % 5 == 0:
                pos = sim.robot.get_pos().cpu().numpy()
                rx, ry, rz = float(pos[0]), float(pos[1]), float(pos[2])
                sim.scene.viewer.set_camera_pose(
                    pos=(rx - 0.4, ry - 0.4, rz + 0.6),
                    lookat=(rx, ry, rz + 0.05),
                )

            # Throttle to real-time FPS
            elapsed = time.time() - t0
            if elapsed < dt:
                time.sleep(dt - elapsed)

    except KeyboardInterrupt:
        print("\nStopping viewer...")
    finally:
        sim.close()


if __name__ == "__main__":
    main()
