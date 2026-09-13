#ifndef SWEEP_AGENT_FIRMWARE_COMPONENTS_ODOMETRY_INCLUDE_ODOMETRY_H_
#define SWEEP_AGENT_FIRMWARE_COMPONENTS_ODOMETRY_INCLUDE_ODOMETRY_H_

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
  float x_mm;          // Robot center X in course mm
  float y_mm;          // Robot center Y in course mm
  float yaw_deg;       // Heading angle in degrees (0 = East, 90 = North)
  float linear_vel_mps;// Linear forward velocity in m/s
  float angular_vel_deg;// Angular velocity in deg/s
} RobotPose;

/**
 * @brief Initialize odometry with starting position and heading.
 * Default starting position for SW start cell is (90.0, 90.0, 0.0 deg).
 */
void odometry_init(float start_x_mm, float start_y_mm, float start_yaw_deg);

/**
 * @brief Update odometry using latest encoder values and IMU heading.
 * 
 * @param left_rad Total accumulated left wheel rotation [rad]
 * @param right_rad Total accumulated right wheel rotation [rad]
 * @param imu_yaw_deg Current IMU heading in degrees
 * @param dt_sec Time interval since last update in seconds
 */
void odometry_update(float left_rad, float right_rad, float imu_yaw_deg, float dt_sec);

/**
 * @brief Get current estimated robot pose.
 */
void odometry_get_pose(RobotPose *pose);

/**
 * @brief Reset position to exact cell center (useful after wall alignment).
 */
void odometry_set_position(float x_mm, float y_mm);

#ifdef __cplusplus
}
#endif

#endif  // SWEEP_AGENT_FIRMWARE_COMPONENTS_ODOMETRY_INCLUDE_ODOMETRY_H_
