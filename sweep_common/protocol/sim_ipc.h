#ifndef SWEEP_COMMON_PROTOCOL_SIM_IPC_H_
#define SWEEP_COMMON_PROTOCOL_SIM_IPC_H_

#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>

#ifdef __cplusplus
extern "C" {
#endif

#define SWEEP_SIM_IPC_NAME "/sweep_sim_ipc"
#define SWEEP_SIM_IPC_MAGIC 0x53574950  // 'S', 'W', 'I', 'P'
#define SWEEP_SIM_IPC_VERSION 1
#define SWEEP_SIM_IPC_SIZE 4096

// Wall sensor channel indexes
#define SIM_WALL_SENSOR_FRONT       0
#define SIM_WALL_SENSOR_LEFT        1
#define SIM_WALL_SENSOR_RIGHT       2
#define SIM_WALL_SENSOR_FRONT_LEFT  3

#pragma pack(push, 1)

/**
 * @brief Header for IPC shared memory state.
 */
typedef struct {
  uint32_t magic;         // SWEEP_SIM_IPC_MAGIC
  uint16_t version;       // SWEEP_SIM_IPC_VERSION
  uint8_t  sim_connected; // 1 if simulation engine is running
  uint8_t  fw_connected;  // 1 if firmware agent is running
} SimIpcHeader;

/**
 * @brief Sensor data published by simulator to firmware agent.
 */
typedef struct {
  uint32_t seq_num;            // Incrementing sequence number
  double   sim_time_sec;       // Simulation timestamp in seconds

  // Wheel Encoders
  float    enc_pos_rad[2];     // [0]=Left, [1]=Right wheel position [rad]
  float    enc_vel_rad_s[2];   // [0]=Left, [1]=Right wheel velocity [rad/s]

  // 6-axis IMU
  float    imu_gyro_rad_s[3];  // Angular velocity [rad/s] (X, Y, Z)
  float    imu_accel_m_s2[3];  // Linear acceleration [m/s^2] (X, Y, Z)
  float    imu_yaw_deg;        // Heading yaw angle in degrees (0 = East, +CCW)

  // Infrared Wall Distance Sensors [mm]
  float    wall_dist_mm[4];    // [0]=Front, [1]=Left, [2]=Right, [3]=Front-Left

  // Ball detection (from robot-mounted camera / sensor)
  uint8_t  ball_detected;      // 1 if ball is in frontal pickup view, 0 otherwise
  float    ball_rel_pos_mm[3]; // Relative position (X=forward, Y=left, Z=up) [mm]

  // Power
  float    battery_voltage_v;  // Simulated battery voltage (e.g. 7.4V)

  // Alignment padding
  uint8_t  reserved[32];
} SimSensorData;

/**
 * @brief Actuator command published by firmware agent to simulator.
 */
typedef struct {
  uint32_t seq_num;            // Incrementing sequence number
  double   cmd_time_sec;       // Command timestamp in seconds

  // Motor Velocity Control
  float    motor_target_rad_s[2]; // [0]=Left, [1]=Right target angular velocity [rad/s]

  // Ball Clamping Arm Servo
  float    arm_servo_angle_deg;   // Target servo angle (0.0 = Open, 90.0 = Clamped)

  // Status & Safety
  uint8_t  status_led;         // Status LED bitmask
  uint16_t buzzer_freq_hz;     // Buzzer frequency in Hz (0 = Silent)
  uint8_t  emergency_stop;     // 1 to immediately halt motors

  // Alignment padding
  uint8_t  reserved[31];
} SimActuatorCmd;

/**
 * @brief Entire shared memory layout.
 */
typedef struct {
  SimIpcHeader   header;
  SimSensorData  sensor_data;
  SimActuatorCmd actuator_cmd;
} SimIpcSharedMemory;

#pragma pack(pop)

#ifdef __cplusplus
}
#endif

#endif  // SWEEP_COMMON_PROTOCOL_SIM_IPC_H_
