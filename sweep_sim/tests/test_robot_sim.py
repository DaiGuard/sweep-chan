"""Tests that RobotSimulator initializes Genesis and syncs with IPC."""

from __future__ import annotations

import pytest
from sweep_sim.robot_sim import RobotSimulator
from sweep_common.protocol.sim_ipc import SimIpcClient


def test_robot_simulator_initialization_and_step():
    # 1. Start RobotSimulator (server side)
    sim = RobotSimulator(show_viewer=False)

    try:
        # 2. Connect client side (representing firmware)
        client = SimIpcClient(is_server=False)

        # 3. Step simulation 5 times
        for _ in range(5):
            sim.step()

        # 4. Check that sensor data is received in client
        s = client.data.sensor_data
        assert s.seq_num >= 5
        assert s.sim_time_sec > 0.0
        assert s.battery_voltage_v > 7.0

        # Initial position is at SW start cell (0.09, 0.09), surrounded by South and West walls
        # South is to right (-90 deg), West is to rear (-180 deg)
        # Front is East (x=0.09 -> East wall is at x=0.18, so front wall distance ~ 90mm or more)
        # Check that wall sensors return valid readings
        for i in range(4):
            assert 0.0 <= s.wall_dist_mm[i] <= 250.0

        # 5. Client sends forward command (10 rad/s to both wheels)
        client.write_actuators(motor_targets=(10.0, 10.0))

        # 6. Step simulation 10 times
        for _ in range(10):
            sim.step()

        # Check that wheels rotated and robot moved
        assert s.enc_pos_rad[0] > 0.0 or s.enc_vel_rad_s[0] > 0.0

    finally:
        client.close()
        sim.close()
