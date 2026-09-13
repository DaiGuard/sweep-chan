"""Unit test for POSIX shared memory IPC (sim_ipc)."""

from __future__ import annotations

import time
import pytest
from sweep_common.protocol.sim_ipc import (
    SimIpcClient,
    SWEEP_SIM_IPC_MAGIC,
    SWEEP_SIM_IPC_VERSION,
)


class TestSimIpc:
    def test_server_and_client_communication(self):
        # 1. Start server (simulator side)
        server = SimIpcClient(is_server=True, name="test_sweep_sim_ipc")
        assert server.data.header.magic == SWEEP_SIM_IPC_MAGIC
        assert server.data.header.version == SWEEP_SIM_IPC_VERSION
        assert server.data.header.sim_connected == 1

        try:
            # 2. Connect client (firmware / test side)
            client = SimIpcClient(is_server=False, name="test_sweep_sim_ipc")
            assert client.data.header.magic == SWEEP_SIM_IPC_MAGIC

            # 3. Server publishes sensor data
            server.update_sensors(
                sim_time=1.234,
                enc_pos=(10.5, -10.5),
                enc_vel=(2.0, -2.0),
                imu_gyro=(0.01, 0.02, 0.5),
                imu_accel=(0.0, 9.81, 0.1),
                imu_yaw=45.0,
                wall_dist=(85.0, 90.0, 92.0, 120.0),
                ball_detected=True,
                ball_rel_pos=(150.0, -20.0, 0.0),
                battery_v=7.35,
            )

            # 4. Client reads sensor data
            s = client.data.sensor_data
            assert s.seq_num == 1
            assert abs(s.sim_time_sec - 1.234) < 1e-4
            assert abs(s.enc_pos_rad[0] - 10.5) < 1e-4
            assert abs(s.enc_pos_rad[1] - (-10.5)) < 1e-4
            assert abs(s.imu_yaw_deg - 45.0) < 1e-4
            assert abs(s.wall_dist_mm[0] - 85.0) < 1e-4
            assert s.ball_detected == 1
            assert abs(s.ball_rel_pos_mm[0] - 150.0) < 1e-4
            assert abs(s.battery_voltage_v - 7.35) < 1e-4

            # 5. Client writes actuator command
            client.write_actuators(
                motor_targets=(5.0, -5.0),
                arm_servo_angle=90.0,
                status_led=3,
                buzzer_freq=440,
                emergency_stop=False,
            )

            # 6. Server reads actuator command
            cmd = server.read_actuators()
            assert cmd["seq_num"] == 1
            assert abs(cmd["motor_target_rad_s"][0] - 5.0) < 1e-4
            assert abs(cmd["motor_target_rad_s"][1] - (-5.0)) < 1e-4
            assert abs(cmd["arm_servo_angle_deg"] - 90.0) < 1e-4
            assert cmd["status_led"] == 3
            assert cmd["buzzer_freq_hz"] == 440
            assert cmd["emergency_stop"] is False

        finally:
            client.close()
            server.close()
