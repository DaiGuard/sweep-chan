#ifndef SWEEP_AGENT_FIRMWARE_COMPONENTS_ODOMETRY_INCLUDE_ODOMETRY_H_
#define SWEEP_AGENT_FIRMWARE_COMPONENTS_ODOMETRY_INCLUDE_ODOMETRY_H_

#include <stdint.h>
#include <stdbool.h>
#include "pose_estimator.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef PoseEstimate RobotPose;

/**
 * @brief Initialize odometry with starting position and heading.
 * Default starting position for SW start cell is (90.0, 90.0, 0.0 deg).
 */
void odometry_init(float start_x_mm, float start_y_mm, float start_yaw_deg);

/**
 * @brief Legacy update odometry using latest encoder values and direct IMU heading.
 */
void odometry_update(float left_rad, float right_rad, float imu_yaw_deg, float dt_sec);

/**
 * @brief Full sensor-fusion update using encoders, 3-axis gyro, and 3-axis accelerometer.
 */
void odometry_update_imu(float left_rad, float right_rad, const float gyro_rad_s[3], const float accel_m_s2[3], float dt_sec);

/**
 * @brief Get current estimated robot pose.
 */
void odometry_get_pose(RobotPose *pose);

/**
 * @brief Reset position to exact cell center (useful after wall alignment).
 */
void odometry_set_position(float x_mm, float y_mm);

/**
 * @brief Reset heading to known angle in degrees.
 */
void odometry_set_heading(float yaw_deg);

#ifdef __cplusplus
}
#endif

#endif  // SWEEP_AGENT_FIRMWARE_COMPONENTS_ODOMETRY_INCLUDE_ODOMETRY_H_
