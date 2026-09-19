"""Tests accuracy of pose estimation (encoder + IMU sensor fusion) against simulation ground truth."""

from __future__ import annotations

import math
import numpy as np
import pytest
from sweep_sim.robot_sim import RobotSimulator
from sweep_common.protocol.sim_ipc import SimIpcClient


class PythonPoseEstimator:
    """Python reference implementation of firmware pose_estimator.cpp for validation."""

    WHEEL_RADIUS_MM = 20.0
    TRACK_WIDTH_MM = 90.0

    def __init__(self, start_x_mm=90.0, start_y_mm=90.0, start_yaw_deg=0.0):
        self.x_mm = start_x_mm
        self.y_mm = start_y_mm
        self.yaw_deg = start_yaw_deg
        self.prev_left_rad = 0.0
        self.prev_right_rad = 0.0
        self.first_update = True
        self.gyro_bias_z = 0.0

    def update(self, left_rad: float, right_rad: float, gyro_rad_s: list[float], dt_sec: float):
        if self.first_update:
            self.prev_left_rad = left_rad
            self.prev_right_rad = right_rad
            self.first_update = False
            return

        if dt_sec <= 1e-6:
            return

        d_left_rad = left_rad - self.prev_left_rad
        d_right_rad = right_rad - self.prev_right_rad
        self.prev_left_rad = left_rad
        self.prev_right_rad = right_rad

        d_left_mm = d_left_rad * self.WHEEL_RADIUS_MM
        d_right_mm = d_right_rad * self.WHEEL_RADIUS_MM
        d_center_mm = (d_left_mm + d_right_mm) / 2.0

        omega_enc_rad_s = ((d_right_mm - d_left_mm) / self.TRACK_WIDTH_MM) / dt_sec
        raw_gyro_z = gyro_rad_s[2]
        omega_gyro_rad_s = raw_gyro_z - self.gyro_bias_z

        current_speed_mps = (d_center_mm / 1000.0) / dt_sec
        if abs(current_speed_mps) < 0.005 and abs(omega_gyro_rad_s) < 0.02:
            self.gyro_bias_z += 0.02 * (raw_gyro_z - self.gyro_bias_z)
            omega_gyro_rad_s = 0.0

        slip_diff = abs(omega_gyro_rad_s - omega_enc_rad_s)
        is_slipping = slip_diff > 0.35

        if is_slipping:
            effective_omega_rad_s = omega_gyro_rad_s
        else:
            effective_omega_rad_s = 0.80 * omega_gyro_rad_s + 0.20 * omega_enc_rad_s

        delta_yaw_rad = effective_omega_rad_s * dt_sec
        current_yaw_rad = math.radians(self.yaw_deg)
        mid_yaw_rad = current_yaw_rad + (delta_yaw_rad / 2.0)

        self.x_mm += d_center_mm * math.cos(mid_yaw_rad)
        self.y_mm += d_center_mm * math.sin(mid_yaw_rad)
        self.yaw_deg = (self.yaw_deg + math.degrees(delta_yaw_rad) + 180.0) % 360.0 - 180.0


def test_pose_estimator_straight_and_turn_accuracy():
    """Validates that PoseEstimator tracks robot trajectory within tight tolerances."""
    sim = RobotSimulator(show_viewer=False)
    client = SimIpcClient(is_server=False)

    estimator = PythonPoseEstimator(start_x_mm=90.0, start_y_mm=90.0, start_yaw_deg=0.0)

    try:
        # 1. Warm-up steps
        for _ in range(10):
            sim.step()
            s = client.data.sensor_data
            estimator.update(s.enc_pos_rad[0], s.enc_pos_rad[1], list(s.imu_gyro_rad_s), 0.01)

        # 2. Drive forward for 1.0 second (~150 mm)
        # Target speed: 0.15 m/s -> wheel ang vel = 0.15 / 0.02 = 7.5 rad/s
        client.write_actuators(motor_targets=(7.5, 7.5))
        for _ in range(100):
            sim.step()
            s = client.data.sensor_data
            estimator.update(s.enc_pos_rad[0], s.enc_pos_rad[1], list(s.imu_gyro_rad_s), 0.01)

        # Stop
        client.write_actuators(motor_targets=(0.0, 0.0))
        for _ in range(20):
            sim.step()
            s = client.data.sensor_data
            estimator.update(s.enc_pos_rad[0], s.enc_pos_rad[1], list(s.imu_gyro_rad_s), 0.01)

        # Compare ground truth with estimator
        gt_pos = sim.robot.get_pos().cpu().numpy()
        q = sim.robot.get_quat().cpu().numpy()
        gt_x_mm = gt_pos[0] * 1000.0
        gt_y_mm = gt_pos[1] * 1000.0
        gt_yaw_deg = math.degrees(math.atan2(2.0 * (q[0] * q[3] + q[1] * q[2]), 1.0 - 2.0 * (q[2]**2 + q[3]**2)))

        pos_err = math.hypot(estimator.x_mm - gt_x_mm, estimator.y_mm - gt_y_mm)
        yaw_err = abs(estimator.yaw_deg - gt_yaw_deg)

        print(f"\n[Forward] GT: ({gt_x_mm:.1f}, {gt_y_mm:.1f}) mm, Yaw: {gt_yaw_deg:.1f} deg")
        print(f"[Forward] Est: ({estimator.x_mm:.1f}, {estimator.y_mm:.1f}) mm, Yaw: {estimator.yaw_deg:.1f} deg")
        print(f"[Forward] Error: pos={pos_err:.2f} mm, yaw={yaw_err:.2f} deg")

        assert pos_err < 15.0, f"Position error {pos_err:.2f} mm exceeds 15mm threshold"
        assert yaw_err < 2.5, f"Yaw error {yaw_err:.2f} deg exceeds 2.5 deg threshold"

        # 3. Turn Left (in-place pivot)
        # Ang vel: 90 deg/s = 1.57 rad/s -> wheel diff = 1.57 * (0.09/2)/0.02 = 3.53 rad/s
        client.write_actuators(motor_targets=(-3.53, 3.53))
        for _ in range(100):  # 1.0 second -> ~90 deg turn
            sim.step()
            s = client.data.sensor_data
            estimator.update(s.enc_pos_rad[0], s.enc_pos_rad[1], list(s.imu_gyro_rad_s), 0.01)

        client.write_actuators(motor_targets=(0.0, 0.0))
        for _ in range(20):
            sim.step()
            s = client.data.sensor_data
            estimator.update(s.enc_pos_rad[0], s.enc_pos_rad[1], list(s.imu_gyro_rad_s), 0.01)

        gt_pos = sim.robot.get_pos().cpu().numpy()
        q = sim.robot.get_quat().cpu().numpy()
        gt_x_mm = gt_pos[0] * 1000.0
        gt_y_mm = gt_pos[1] * 1000.0
        gt_yaw_deg = math.degrees(math.atan2(2.0 * (q[0] * q[3] + q[1] * q[2]), 1.0 - 2.0 * (q[2]**2 + q[3]**2)))

        pos_err = math.hypot(estimator.x_mm - gt_x_mm, estimator.y_mm - gt_y_mm)
        yaw_err = abs((estimator.yaw_deg - gt_yaw_deg + 180.0) % 360.0 - 180.0)

        print(f"\n[Turn] GT: ({gt_x_mm:.1f}, {gt_y_mm:.1f}) mm, Yaw: {gt_yaw_deg:.1f} deg")
        print(f"[Turn] Est: ({estimator.x_mm:.1f}, {estimator.y_mm:.1f}) mm, Yaw: {estimator.yaw_deg:.1f} deg")
        print(f"[Turn] Error: pos={pos_err:.2f} mm, yaw={yaw_err:.2f} deg")

        assert pos_err < 15.0, f"Position error {pos_err:.2f} mm exceeds 15mm threshold"
        assert yaw_err < 3.0, f"Yaw error {yaw_err:.2f} deg exceeds 3.0 deg threshold"

    finally:
        client.close()
        sim.close()
