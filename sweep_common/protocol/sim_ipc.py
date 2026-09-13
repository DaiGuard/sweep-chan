"""Python wrapper for sweep_sim POSIX shared memory IPC.

Maps /sweep_sim_ipc using ctypes for zero-copy synchronization between
the Genesis simulator (Python) and the agent firmware (C++ / POSIX).
"""

from __future__ import annotations

import ctypes
from multiprocessing import shared_memory
import os
import sys
import time

SWEEP_SIM_IPC_NAME = "sweep_sim_ipc"  # Maps to /dev/shm/sweep_sim_ipc
SWEEP_SIM_IPC_MAGIC = 0x53574950      # 'S', 'W', 'I', 'P'
SWEEP_SIM_IPC_VERSION = 1
SWEEP_SIM_IPC_SIZE = 4096


class SimIpcHeader(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("magic", ctypes.c_uint32),
        ("version", ctypes.c_uint16),
        ("sim_connected", ctypes.c_uint8),
        ("fw_connected", ctypes.c_uint8),
    ]


class SimSensorData(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("seq_num", ctypes.c_uint32),
        ("sim_time_sec", ctypes.c_double),
        ("enc_pos_rad", ctypes.c_float * 2),
        ("enc_vel_rad_s", ctypes.c_float * 2),
        ("imu_gyro_rad_s", ctypes.c_float * 3),
        ("imu_accel_m_s2", ctypes.c_float * 3),
        ("imu_yaw_deg", ctypes.c_float),
        ("wall_dist_mm", ctypes.c_float * 4),
        ("ball_detected", ctypes.c_uint8),
        ("ball_rel_pos_mm", ctypes.c_float * 3),
        ("battery_voltage_v", ctypes.c_float),
        ("reserved", ctypes.c_uint8 * 32),
    ]


class SimActuatorCmd(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("seq_num", ctypes.c_uint32),
        ("cmd_time_sec", ctypes.c_double),
        ("motor_target_rad_s", ctypes.c_float * 2),
        ("arm_servo_angle_deg", ctypes.c_float),
        ("status_led", ctypes.c_uint8),
        ("buzzer_freq_hz", ctypes.c_uint16),
        ("emergency_stop", ctypes.c_uint8),
        ("reserved", ctypes.c_uint8 * 31),
    ]


class SimIpcSharedMemory(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("header", SimIpcHeader),
        ("sensor_data", SimSensorData),
        ("actuator_cmd", SimActuatorCmd),
    ]


class SimIpcClient:
    """Manages POSIX shared memory connection for simulator or test harness."""

    def __init__(self, is_server: bool = True, name: str = SWEEP_SIM_IPC_NAME):
        self.name = name
        self.is_server = is_server
        self.shm: shared_memory.SharedMemory | None = None

        if self.is_server:
            # Clean up stale shared memory if exists
            try:
                stale = shared_memory.SharedMemory(name=self.name)
                stale.close()
                stale.unlink()
            except FileNotFoundError:
                pass

            self.shm = shared_memory.SharedMemory(
                name=self.name, create=True, size=SWEEP_SIM_IPC_SIZE
            )
            # Initialize memory to zero
            self.shm.buf[:SWEEP_SIM_IPC_SIZE] = b"\x00" * SWEEP_SIM_IPC_SIZE
        else:
            # Client connects to existing memory
            self.shm = shared_memory.SharedMemory(name=self.name)

        # Cast buffer to ctypes structure using from_address to avoid buffer export locks
        addr = ctypes.addressof(ctypes.c_char.from_buffer(self.shm.buf))
        self.data = SimIpcSharedMemory.from_address(addr)

        if self.is_server:
            self.data.header.magic = SWEEP_SIM_IPC_MAGIC
            self.data.header.version = SWEEP_SIM_IPC_VERSION
            self.data.header.sim_connected = 1
            self.data.sensor_data.battery_voltage_v = 7.4

    def update_sensors(
        self,
        sim_time: float,
        enc_pos: tuple[float, float],
        enc_vel: tuple[float, float],
        imu_gyro: tuple[float, float, float],
        imu_accel: tuple[float, float, float],
        imu_yaw: float,
        wall_dist: tuple[float, float, float, float],
        ball_detected: bool = False,
        ball_rel_pos: tuple[float, float, float] = (0.0, 0.0, 0.0),
        battery_v: float = 7.4,
    ):
        """Publishes fresh sensor data to shared memory."""
        s = self.data.sensor_data
        s.sim_time_sec = sim_time
        s.enc_pos_rad[0] = enc_pos[0]
        s.enc_pos_rad[1] = enc_pos[1]
        s.enc_vel_rad_s[0] = enc_vel[0]
        s.enc_vel_rad_s[1] = enc_vel[1]

        s.imu_gyro_rad_s[0] = imu_gyro[0]
        s.imu_gyro_rad_s[1] = imu_gyro[1]
        s.imu_gyro_rad_s[2] = imu_gyro[2]

        s.imu_accel_m_s2[0] = imu_accel[0]
        s.imu_accel_m_s2[1] = imu_accel[1]
        s.imu_accel_m_s2[2] = imu_accel[2]

        s.imu_yaw_deg = imu_yaw

        for i in range(4):
            s.wall_dist_mm[i] = wall_dist[i]

        s.ball_detected = 1 if ball_detected else 0
        s.ball_rel_pos_mm[0] = ball_rel_pos[0]
        s.ball_rel_pos_mm[1] = ball_rel_pos[1]
        s.ball_rel_pos_mm[2] = ball_rel_pos[2]

        s.battery_voltage_v = battery_v
        s.seq_num += 1

    def read_actuators(self) -> dict:
        """Reads latest actuator command from shared memory."""
        c = self.data.actuator_cmd
        return {
            "seq_num": int(c.seq_num),
            "cmd_time_sec": float(c.cmd_time_sec),
            "motor_target_rad_s": (float(c.motor_target_rad_s[0]), float(c.motor_target_rad_s[1])),
            "arm_servo_angle_deg": float(c.arm_servo_angle_deg),
            "status_led": int(c.status_led),
            "buzzer_freq_hz": int(c.buzzer_freq_hz),
            "emergency_stop": bool(c.emergency_stop),
        }

    def write_actuators(
        self,
        motor_targets: tuple[float, float],
        arm_servo_angle: float = 0.0,
        status_led: int = 0,
        buzzer_freq: int = 0,
        emergency_stop: bool = False,
    ):
        """Firmware or test harness writing actuator commands."""
        c = self.data.actuator_cmd
        c.cmd_time_sec = time.time()
        c.motor_target_rad_s[0] = motor_targets[0]
        c.motor_target_rad_s[1] = motor_targets[1]
        c.arm_servo_angle_deg = arm_servo_angle
        c.status_led = status_led
        c.buzzer_freq_hz = buzzer_freq
        c.emergency_stop = 1 if emergency_stop else 0
        c.seq_num += 1

    def close(self):
        """Closes and optionally unlinks shared memory."""
        if self.shm is not None:
            if self.is_server and self.data is not None:
                self.data.header.sim_connected = 0
            elif not self.is_server and self.data is not None:
                self.data.header.fw_connected = 0

            # Release buffer reference before closing to prevent BufferError
            self.data = None
            self.shm.close()
            if self.is_server:
                try:
                    self.shm.unlink()
                except FileNotFoundError:
                    pass
            self.shm = None
