#ifndef SWEEP_AGENT_FIRMWARE_COMPONENTS_ODOMETRY_INCLUDE_POSE_ESTIMATOR_H_
#define SWEEP_AGENT_FIRMWARE_COMPONENTS_ODOMETRY_INCLUDE_POSE_ESTIMATOR_H_

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
  float x_mm;             // Estimated course position X in mm
  float y_mm;             // Estimated course position Y in mm
  float yaw_deg;          // Heading angle in degrees (0 = East, 90 = North, +CCW)
  float linear_vel_mps;   // Forward velocity in m/s
  float angular_vel_deg_s;// Angular velocity in deg/s
  bool  is_slipping;      // Wheel slip detected flag
} PoseEstimate;

/**
 * @brief Initialize pose estimator with starting coordinates and heading.
 */
void pose_estimator_init(float start_x_mm, float start_y_mm, float start_yaw_deg);

/**
 * @brief Update pose estimation using encoder positions, 3-axis gyro, and 3-axis accelerometer.
 * Performs slip detection, bias cancellation, and 2nd-order Runge-Kutta integration.
 * 
 * @param left_rad Total accumulated left wheel angle [rad]
 * @param right_rad Total accumulated right wheel angle [rad]
 * @param gyro_rad_s 3-axis angular velocity from IMU [rad/s] (X, Y, Z)
 * @param accel_m_s2 3-axis linear acceleration from IMU [m/s^2] (X, Y, Z)
 * @param dt_sec Time elapsed since last update in seconds
 */
void pose_estimator_update(float left_rad, float right_rad,
                           const float gyro_rad_s[3],
                           const float accel_m_s2[3],
                           float dt_sec);

/**
 * @brief Get current estimated robot pose.
 */
void pose_estimator_get_pose(PoseEstimate *pose);

/**
 * @brief Reset or snap position to known coordinates (e.g. cell center after wall alignment).
 */
void pose_estimator_set_position(float x_mm, float y_mm);

/**
 * @brief Reset heading to known angle in degrees.
 */
void pose_estimator_set_heading(float yaw_deg);

#ifdef __cplusplus
}
#endif

#endif  // SWEEP_AGENT_FIRMWARE_COMPONENTS_ODOMETRY_INCLUDE_POSE_ESTIMATOR_H_
