#include "agent_hal.h"
#include "sim_ipc.h"

#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/time.h>
#include <unistd.h>
#include <cstring>
#include <cstdio>

static int s_shm_fd = -1;
static SimIpcSharedMemory *s_ipc_mem = nullptr;
static struct timeval s_start_time;

bool agent_hal_init(void) {
  gettimeofday(&s_start_time, nullptr);

  // Open existing POSIX shared memory created by simulator
  s_shm_fd = shm_open(SWEEP_SIM_IPC_NAME, O_RDWR, 0666);
  if (s_shm_fd < 0) {
    s_shm_fd = shm_open(SWEEP_SIM_IPC_NAME, O_CREAT | O_RDWR, 0666);
    if (s_shm_fd < 0) {
      perror("[AgentHAL] shm_open failed");
      return false;
    }
    if (ftruncate(s_shm_fd, SWEEP_SIM_IPC_SIZE) != 0) {
      perror("[AgentHAL] ftruncate failed");
      close(s_shm_fd);
      s_shm_fd = -1;
      return false;
    }
  }

  void *ptr = mmap(nullptr, SWEEP_SIM_IPC_SIZE, PROT_READ | PROT_WRITE, MAP_SHARED, s_shm_fd, 0);
  if (ptr == MAP_FAILED) {
    perror("[AgentHAL] mmap failed");
    close(s_shm_fd);
    s_shm_fd = -1;
    return false;
  }

  s_ipc_mem = static_cast<SimIpcSharedMemory *>(ptr);
  s_ipc_mem->header.fw_connected = 1;

  printf("[AgentHAL] Successfully connected to shared memory IPC: %s\n", SWEEP_SIM_IPC_NAME);
  return true;
}

void agent_hal_close(void) {
  if (s_ipc_mem != nullptr) {
    s_ipc_mem->header.fw_connected = 0;
    munmap(s_ipc_mem, SWEEP_SIM_IPC_SIZE);
    s_ipc_mem = nullptr;
  }
  if (s_shm_fd >= 0) {
    close(s_shm_fd);
    s_shm_fd = -1;
  }
}

void agent_hal_motor_set_velocity(float left_rad_s, float right_rad_s) {
  if (s_ipc_mem == nullptr) return;

  s_ipc_mem->actuator_cmd.motor_target_rad_s[0] = left_rad_s;
  s_ipc_mem->actuator_cmd.motor_target_rad_s[1] = right_rad_s;
  s_ipc_mem->actuator_cmd.cmd_time_sec = agent_hal_millis() / 1000.0;
  s_ipc_mem->actuator_cmd.seq_num++;
}

void agent_hal_encoder_read(float *left_rad, float *right_rad, float *left_vel, float *right_vel) {
  if (s_ipc_mem == nullptr) {
    if (left_rad) *left_rad = 0.0f;
    if (right_rad) *right_rad = 0.0f;
    if (left_vel) *left_vel = 0.0f;
    if (right_vel) *right_vel = 0.0f;
    return;
  }

  if (left_rad) *left_rad = s_ipc_mem->sensor_data.enc_pos_rad[0];
  if (right_rad) *right_rad = s_ipc_mem->sensor_data.enc_pos_rad[1];
  if (left_vel) *left_vel = s_ipc_mem->sensor_data.enc_vel_rad_s[0];
  if (right_vel) *right_vel = s_ipc_mem->sensor_data.enc_vel_rad_s[1];
}

void agent_hal_imu_read(float gyro[3], float accel[3], float *yaw_deg) {
  if (s_ipc_mem == nullptr) {
    if (gyro) memset(gyro, 0, sizeof(float) * 3);
    if (accel) memset(accel, 0, sizeof(float) * 3);
    if (yaw_deg) *yaw_deg = 0.0f;
    return;
  }

  if (gyro) {
    gyro[0] = s_ipc_mem->sensor_data.imu_gyro_rad_s[0];
    gyro[1] = s_ipc_mem->sensor_data.imu_gyro_rad_s[1];
    gyro[2] = s_ipc_mem->sensor_data.imu_gyro_rad_s[2];
  }
  if (accel) {
    accel[0] = s_ipc_mem->sensor_data.imu_accel_m_s2[0];
    accel[1] = s_ipc_mem->sensor_data.imu_accel_m_s2[1];
    accel[2] = s_ipc_mem->sensor_data.imu_accel_m_s2[2];
  }
  if (yaw_deg) {
    *yaw_deg = s_ipc_mem->sensor_data.imu_yaw_deg;
  }
}

void agent_hal_wall_sensors_read(float dist_mm[4]) {
  if (s_ipc_mem == nullptr) {
    for (int i = 0; i < 4; ++i) dist_mm[i] = 250.0f;
    return;
  }

  for (int i = 0; i < 4; ++i) {
    dist_mm[i] = s_ipc_mem->sensor_data.wall_dist_mm[i];
  }
}

bool agent_hal_ball_sensor_read(float rel_pos_mm[3]) {
  if (s_ipc_mem == nullptr) return false;

  bool detected = (s_ipc_mem->sensor_data.ball_detected != 0);
  if (detected && rel_pos_mm) {
    rel_pos_mm[0] = s_ipc_mem->sensor_data.ball_rel_pos_mm[0];
    rel_pos_mm[1] = s_ipc_mem->sensor_data.ball_rel_pos_mm[1];
    rel_pos_mm[2] = s_ipc_mem->sensor_data.ball_rel_pos_mm[2];
  }
  return detected;
}

void agent_hal_arm_set_angle(float angle_deg) {
  if (s_ipc_mem == nullptr) return;

  s_ipc_mem->actuator_cmd.arm_servo_angle_deg = angle_deg;
  s_ipc_mem->actuator_cmd.seq_num++;
}

void agent_hal_emergency_stop(bool stop) {
  if (s_ipc_mem == nullptr) return;

  s_ipc_mem->actuator_cmd.emergency_stop = stop ? 1 : 0;
  if (stop) {
    s_ipc_mem->actuator_cmd.motor_target_rad_s[0] = 0.0f;
    s_ipc_mem->actuator_cmd.motor_target_rad_s[1] = 0.0f;
  }
  s_ipc_mem->actuator_cmd.seq_num++;
}

float agent_hal_battery_get_voltage(void) {
  if (s_ipc_mem == nullptr) return 7.4f;
  return s_ipc_mem->sensor_data.battery_voltage_v;
}

void agent_hal_delay_ms(uint32_t ms) {
  usleep(static_cast<useconds_t>(ms) * 1000);
}

uint32_t agent_hal_millis(void) {
  struct timeval now;
  gettimeofday(&now, nullptr);
  return static_cast<uint32_t>((now.tv_sec - s_start_time.tv_sec) * 1000 +
                               (now.tv_usec - s_start_time.tv_usec) / 1000);
}
