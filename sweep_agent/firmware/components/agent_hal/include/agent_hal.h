#ifndef SWEEP_AGENT_FIRMWARE_COMPONENTS_AGENT_HAL_INCLUDE_AGENT_HAL_H_
#define SWEEP_AGENT_FIRMWARE_COMPONENTS_AGENT_HAL_INCLUDE_AGENT_HAL_H_

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/**
 * @brief Initialize Hardware Abstraction Layer.
 * In simulation mode (Linux target), connects to POSIX shared memory /sweep_sim_ipc.
 * In hardware mode (ESP32-S3), initializes GPIO, ADC, UART, I2C, and PWM.
 * 
 * @return true if initialization succeeded, false otherwise.
 */
bool agent_hal_init(void);

/**
 * @brief Close HAL and release resources.
 */
void agent_hal_close(void);

/**
 * @brief Set target velocities for left and right drive wheels.
 * 
 * @param left_rad_s Target angular velocity for left wheel [rad/s]
 * @param right_rad_s Target angular velocity for right wheel [rad/s]
 */
void agent_hal_motor_set_velocity(float left_rad_s, float right_rad_s);

/**
 * @brief Read wheel encoder positions and velocities.
 * 
 * @param left_rad Output: Left wheel angle [rad]
 * @param right_rad Output: Right wheel angle [rad]
 * @param left_vel Output: Left wheel angular velocity [rad/s]
 * @param right_vel Output: Right wheel angular velocity [rad/s]
 */
void agent_hal_encoder_read(float *left_rad, float *right_rad, float *left_vel, float *right_vel);

/**
 * @brief Read 6-axis IMU values and calculated yaw angle.
 * 
 * @param gyro Output: 3-axis angular velocity [rad/s] (X, Y, Z)
 * @param accel Output: 3-axis linear acceleration [m/s^2] (X, Y, Z)
 * @param yaw_deg Output: Compass heading yaw angle in degrees (0 = East, +CCW)
 */
void agent_hal_imu_read(float gyro[3], float accel[3], float *yaw_deg);

/**
 * @brief Read 4-channel infrared wall distance sensors.
 * 
 * @param dist_mm Output: [0]=Front, [1]=Left, [2]=Right, [3]=Front-Left distance in mm
 */
void agent_hal_wall_sensors_read(float dist_mm[4]);

/**
 * @brief Read ball detection status and relative coordinates.
 * 
 * @param rel_pos_mm Output: Relative coordinates [mm] (X=forward, Y=left, Z=up)
 * @return true if ball is visible in pickup range, false otherwise
 */
bool agent_hal_ball_sensor_read(float rel_pos_mm[3]);

/**
 * @brief Set ball clamping arm servo angle.
 * 
 * @param angle_deg Target angle (0.0 = Open, 90.0 = Clamped)
 */
void agent_hal_arm_set_angle(float angle_deg);

/**
 * @brief Set emergency stop state.
 * 
 * @param stop true to cut motor power immediately
 */
void agent_hal_emergency_stop(bool stop);

/**
 * @brief Read simulated/real battery voltage.
 * 
 * @return Battery voltage in Volts (e.g. 7.4)
 */
float agent_hal_battery_get_voltage(void);

/**
 * @brief Millisecond delay (wraps vTaskDelay or usleep).
 */
void agent_hal_delay_ms(uint32_t ms);

/**
 * @brief Get elapsed time in milliseconds.
 */
uint32_t agent_hal_millis(void);

#ifdef __cplusplus
}
#endif

#endif  // SWEEP_AGENT_FIRMWARE_COMPONENTS_AGENT_HAL_INCLUDE_AGENT_HAL_H_
