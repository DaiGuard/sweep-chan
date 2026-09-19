#include "odometry.h"
#include <cmath>

static float s_prev_imu_yaw = 0.0f;
static bool s_has_prev_yaw = false;

void odometry_init(float start_x_mm, float start_y_mm, float start_yaw_deg) {
  pose_estimator_init(start_x_mm, start_y_mm, start_yaw_deg);
  s_prev_imu_yaw = start_yaw_deg;
  s_has_prev_yaw = false;
}

void odometry_update(float left_rad, float right_rad, float imu_yaw_deg, float dt_sec) {
  if (dt_sec <= 1e-6f) return;

  float gyro_z_rad_s = 0.0f;
  if (s_has_prev_yaw) {
    float dyaw_deg = imu_yaw_deg - s_prev_imu_yaw;
    while (dyaw_deg > 180.0f) dyaw_deg -= 360.0f;
    while (dyaw_deg < -180.0f) dyaw_deg += 360.0f;
    gyro_z_rad_s = (dyaw_deg * (static_cast<float>(M_PI) / 180.0f)) / dt_sec;
  } else {
    s_has_prev_yaw = true;
  }
  s_prev_imu_yaw = imu_yaw_deg;

  float gyro[3] = {0.0f, 0.0f, gyro_z_rad_s};
  float accel[3] = {0.0f, 0.0f, 9.81f};

  pose_estimator_update(left_rad, right_rad, gyro, accel, dt_sec);
}

void odometry_update_imu(float left_rad, float right_rad, const float gyro_rad_s[3], const float accel_m_s2[3], float dt_sec) {
  pose_estimator_update(left_rad, right_rad, gyro_rad_s, accel_m_s2, dt_sec);
}

void odometry_get_pose(RobotPose *pose) {
  pose_estimator_get_pose(pose);
}

void odometry_set_position(float x_mm, float y_mm) {
  pose_estimator_set_position(x_mm, y_mm);
}

void odometry_set_heading(float yaw_deg) {
  pose_estimator_set_heading(yaw_deg);
}
