#include "odometry.h"
#include <cmath>

static const float WHEEL_RADIUS_MM = 20.0f;
static const float TRACK_WIDTH_MM  = 90.0f;

static RobotPose s_pose;
static float s_prev_left_rad = 0.0f;
static float s_prev_right_rad = 0.0f;
static bool s_first_update = true;

void odometry_init(float start_x_mm, float start_y_mm, float start_yaw_deg) {
  s_pose.x_mm = start_x_mm;
  s_pose.y_mm = start_y_mm;
  s_pose.yaw_deg = start_yaw_deg;
  s_pose.linear_vel_mps = 0.0f;
  s_pose.angular_vel_deg = 0.0f;
  s_first_update = true;
}

void odometry_update(float left_rad, float right_rad, float imu_yaw_deg, float dt_sec) {
  if (s_first_update) {
    s_prev_left_rad = left_rad;
    s_prev_right_rad = right_rad;
    s_pose.yaw_deg = imu_yaw_deg;
    s_first_update = false;
    return;
  }

  if (dt_sec <= 1e-6f) return;

  float d_left_rad = left_rad - s_prev_left_rad;
  float d_right_rad = right_rad - s_prev_right_rad;
  s_prev_left_rad = left_rad;
  s_prev_right_rad = right_rad;

  // Arc distance traveled by each wheel in mm
  float d_left_mm = d_left_rad * WHEEL_RADIUS_MM;
  float d_right_mm = d_right_rad * WHEEL_RADIUS_MM;

  // Center displacement in mm
  float d_center_mm = (d_left_mm + d_right_mm) / 2.0f;

  // Heading calculation: fuse IMU with encoder delta
  float d_theta_enc_rad = (d_right_mm - d_left_mm) / TRACK_WIDTH_MM;
  float d_theta_enc_deg = d_theta_enc_rad * (180.0f / static_cast<float>(M_PI));

  // Directly track IMU yaw as primary compass, using delta for midpoint integration
  float mid_yaw_deg = (s_pose.yaw_deg + imu_yaw_deg) / 2.0f;
  float mid_yaw_rad = mid_yaw_deg * (static_cast<float>(M_PI) / 180.0f);

  s_pose.x_mm += d_center_mm * std::cos(mid_yaw_rad);
  s_pose.y_mm += d_center_mm * std::sin(mid_yaw_rad);
  s_pose.yaw_deg = imu_yaw_deg;

  s_pose.linear_vel_mps = (d_center_mm / 1000.0f) / dt_sec;
  s_pose.angular_vel_deg = d_theta_enc_deg / dt_sec;
}

void odometry_get_pose(RobotPose *pose) {
  if (pose) {
    *pose = s_pose;
  }
}

void odometry_set_position(float x_mm, float y_mm) {
  s_pose.x_mm = x_mm;
  s_pose.y_mm = y_mm;
}
