"""Genesis-based physics simulation engine for sweep_agent with shared memory IPC."""

from __future__ import annotations

import json
import math
from pathlib import Path
import time
import genesis as gs
import numpy as np

from sweep_common.protocol.sim_ipc import SimIpcClient


class RobotSimulator:
    """Simulates sweep_agent in the RoboSweep maze with realistic sensors and actuators."""

    WHEEL_RADIUS_M = 0.020
    TRACK_WIDTH_M = 0.090

    def __init__(
        self,
        course_map_path: str | Path | None = None,
        show_viewer: bool = False,
        substep_dt: float = 0.01,
    ):
        self.substep_dt = substep_dt
        self.show_viewer = show_viewer

        # 1. Load course map
        if course_map_path is None:
            models_dir = Path(__file__).resolve().parents[2] / "models"
            course_map_path = models_dir / "course" / "course_map.json"
        
        with open(course_map_path, "r", encoding="utf-8") as f:
            self.course_data = json.load(f)

        self.bitmask_grid = np.array(
            self.course_data["course_map"]["bitmask_grid"]
            if "course_map" in self.course_data
            else self.course_data["bitmask_grid"],
            dtype=np.uint8,
        )

        # 2. Initialize Genesis
        if not getattr(gs, "_initialized", False):
            gs.init(backend=gs.cpu)
        self.scene = gs.Scene(
            sim_options=gs.options.SimOptions(
                dt=self.substep_dt,
                substeps=2,
            ),
            viewer_options=gs.options.ViewerOptions(
                res=(1280, 720),
                camera_pos=(1.44, -0.6, 2.2),
                camera_lookat=(1.44, 0.72, 0.0),
                camera_fov=55.0,
            ),
            show_viewer=self.show_viewer,
        )

        # 3. Add ground plane
        self.plane = self.scene.add_entity(
            gs.morphs.Plane(),
        )

        # 4. Build Maze Walls
        self._build_maze_walls()

        # 5. Load Robot URDF
        urdf_path = str(
            Path(__file__).resolve().parents[2]
            / "models"
            / "sweep_agent"
            / "sweep_agent.urdf"
        )
        # Initial pose: South-West start cell center (0.09, 0.09, 0.005), facing East (0 deg)
        self.robot = self.scene.add_entity(
            gs.morphs.URDF(
                file=urdf_path,
                pos=(0.09, 0.09, 0.005),
                euler=(0.0, 0.0, 0.0),
                fixed=False,
            ),
        )

        # 6. Build Scene
        self.scene.build()

        # Find wheel joints for velocity control
        self.left_wheel_dof = None
        self.right_wheel_dof = None
        for j in self.robot.joints:
            if j.name == "left_wheel_joint":
                self.left_wheel_dof = j.dof_idx_local
            elif j.name == "right_wheel_joint":
                self.right_wheel_dof = j.dof_idx_local

        # 7. Setup IPC
        self.ipc = SimIpcClient(is_server=True)
        self.sim_time = 0.0

    def _build_maze_walls(self):
        """Constructs static boxes for maze walls according to course bitmask grid."""
        cell_size = 0.180
        wall_height = 0.050
        wall_thick = 0.012
        wall_len = 0.180

        # Horizontal walls (Y lines): gy in 0..8, gx in 0..15
        for gy in range(9):
            for gx in range(16):
                has_wall = False
                if gy == 0:
                    has_wall = True
                elif gy == 8:
                    has_wall = True
                else:
                    has_wall = bool(self.bitmask_grid[gy - 1, gx] & 1)

                if has_wall:
                    x = (gx + 0.5) * cell_size
                    y = gy * cell_size
                    self.scene.add_entity(
                        gs.morphs.Box(
                            size=(wall_len, wall_thick, wall_height),
                            pos=(x, y, wall_height / 2.0),
                            fixed=True,
                        ),
                    )

        # Vertical walls (X lines): gx in 0..16, gy in 0..7
        for gx in range(17):
            for gy in range(8):
                has_wall = False
                if gx == 0:
                    has_wall = True
                elif gx == 16:
                    has_wall = True
                else:
                    has_wall = bool(self.bitmask_grid[gy, gx - 1] & 2)

                if has_wall:
                    x = gx * cell_size
                    y = (gy + 0.5) * cell_size
                    self.scene.add_entity(
                        gs.morphs.Box(
                            size=(wall_thick, wall_len, wall_height),
                            pos=(x, y, wall_height / 2.0),
                            fixed=True,
                        ),
                    )

    def compute_wall_distances(self, robot_x: float, robot_y: float, robot_yaw_rad: float) -> tuple[float, float, float, float]:
        """Calculates distance to nearest walls in 4 directions [mm] using grid raymarching."""
        # Sensor directions relative to robot body:
        # 0: Front (0 deg)
        # 1: Left (+90 deg)
        # 2: Right (-90 deg)
        # 3: Front-Left (+45 deg)
        sensor_angles = [0.0, math.pi / 2.0, -math.pi / 2.0, math.pi / 4.0]
        max_dist_m = 0.250  # 250mm
        step_m = 0.005      # 5mm step

        dists_mm = []
        cell_size = 0.180
        wall_thick = 0.012

        for rel_angle in sensor_angles:
            ray_yaw = robot_yaw_rad + rel_angle
            cos_a = math.cos(ray_yaw)
            sin_a = math.sin(ray_yaw)

            hit_dist = max_dist_m
            dist = 0.035  # start from robot perimeter
            while dist <= max_dist_m:
                rx = robot_x + dist * cos_a
                ry = robot_y + dist * sin_a

                # Check boundary walls
                if rx <= wall_thick / 2.0 or rx >= 2.880 - wall_thick / 2.0 or ry <= wall_thick / 2.0 or ry >= 1.440 - wall_thick / 2.0:
                    hit_dist = dist
                    break

                # Check cell wall coordinates
                col = int(rx // cell_size)
                row = int(ry // cell_size)
                if 0 <= col < 16 and 0 <= row < 8:
                    dx_in_cell = rx - col * cell_size
                    dy_in_cell = ry - row * cell_size
                    mask = self.bitmask_grid[row, col]

                    # North wall (dy near cell_size)
                    if (mask & 1) and (dy_in_cell >= cell_size - wall_thick):
                        hit_dist = dist
                        break
                    # East wall (dx near cell_size)
                    if (mask & 2) and (dx_in_cell >= cell_size - wall_thick):
                        hit_dist = dist
                        break
                    # South wall (dy near 0)
                    if (mask & 4) and (dy_in_cell <= wall_thick):
                        hit_dist = dist
                        break
                    # West wall (dx near 0)
                    if (mask & 8) and (dx_in_cell <= wall_thick):
                        hit_dist = dist
                        break

                dist += step_m

            dists_mm.append(hit_dist * 1000.0)

        return (dists_mm[0], dists_mm[1], dists_mm[2], dists_mm[3])

    def step(self):
        """Advances simulation by one step, syncing sensors and actuators via IPC."""
        # 1. Read command from firmware via IPC
        cmd = self.ipc.read_actuators()
        left_cmd_vel = cmd["motor_target_rad_s"][0]
        right_cmd_vel = cmd["motor_target_rad_s"][1]

        if cmd["emergency_stop"]:
            left_cmd_vel = 0.0
            right_cmd_vel = 0.0

        # Apply wheel velocities
        if self.left_wheel_dof is not None and self.right_wheel_dof is not None:
            self.robot.control_dofs_velocity(
                [left_cmd_vel, right_cmd_vel],
                [self.left_wheel_dof, self.right_wheel_dof],
            )

        # 2. Physics Step
        self.scene.step()
        self.sim_time += self.substep_dt

        # 3. Read Robot State
        pos = self.robot.get_pos().cpu().numpy()
        rx, ry = float(pos[0]), float(pos[1])

        # Get orientation euler angles
        # get_quat returns (w, x, y, z)
        q = self.robot.get_quat().cpu().numpy()
        # Yaw calculation from quaternion
        yaw_rad = math.atan2(2.0 * (q[0] * q[3] + q[1] * q[2]), 1.0 - 2.0 * (q[2]**2 + q[3]**2))
        yaw_deg = math.degrees(yaw_rad)

        # Wheel encoder states
        dof_pos = self.robot.get_dofs_position().cpu().numpy()
        dof_vel = self.robot.get_dofs_velocity().cpu().numpy()
        left_enc_pos = float(dof_pos[self.left_wheel_dof]) if self.left_wheel_dof is not None else 0.0
        right_enc_pos = float(dof_pos[self.right_wheel_dof]) if self.right_wheel_dof is not None else 0.0
        left_enc_vel = float(dof_vel[self.left_wheel_dof]) if self.left_wheel_dof is not None else 0.0
        right_enc_vel = float(dof_vel[self.right_wheel_dof]) if self.right_wheel_dof is not None else 0.0

        # IMU angular velocity and linear acceleration
        ang_vel = self.robot.get_ang().cpu().numpy()
        lin_acc = (0.0, 0.0, 9.81)

        # Wall distance sensors
        wall_dist = self.compute_wall_distances(rx, ry, yaw_rad)

        # 4. Publish to IPC
        self.ipc.update_sensors(
            sim_time=self.sim_time,
            enc_pos=(left_enc_pos, right_enc_pos),
            enc_vel=(left_enc_vel, right_enc_vel),
            imu_gyro=(float(ang_vel[0]), float(ang_vel[1]), float(ang_vel[2])),
            imu_accel=lin_acc,
            imu_yaw=yaw_deg,
            wall_dist=wall_dist,
            ball_detected=False,
            ball_rel_pos=(0.0, 0.0, 0.0),
            battery_v=7.4,
        )

    def close(self):
        self.ipc.close()
