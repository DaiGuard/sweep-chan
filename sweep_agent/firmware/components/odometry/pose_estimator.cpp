#include "pose_estimator.h"
#include <cmath>

static const float WHEEL_RADIUS_MM = 20.0f;
static const float TRACK_WIDTH_MM  = 90.0f;
static const float RAD_TO_DEG      = 180.0f / static_cast<float>(M_PI);
static const float DEG_TO_RAD      = static_cast<float>(M_PI) / 180.0f;

static PoseEstimate s_pose;
static float s_prev_left_rad = 0.0f;
static float s_prev_right_rad = 0.0f;
static bool s_first_update = true;

// Gyro Z-axis zero-rate drift bias
static float s_gyro_bias_z = 0.0f;

void pose_estimator_init(float start_x_mm, float start_y_mm, float start_yaw_deg) {
  s_pose.x_mm = start_x_mm;
  s_pose.y_mm = start_y_mm;
  s_pose.yaw_deg = start_yaw_deg;
  s_pose.linear_vel_mps = 0.0f;
  s_pose.angular_vel_deg_s = 0.0f;
  s_pose.is_slipping = false;

  s_gyro_bias_z = 0.0f;
  s_first_update = true;
}

static float normalize_deg(float deg) {
  while (deg > 180.0f) deg -= 360.0f;
  while (deg <= -180.0f) deg += 360.0f;
  return deg;
}

void pose_estimator_update(float left_rad, float right_rad,
                           const float gyro_rad_s[3],
                           const float accel_m_s2[3],
                           float dt_sec) {
  if (s_first_update) {
    s_prev_left_rad = left_rad;
    s_prev_right_rad = right_rad;
    s_first_update = false;
    return;
  }

  if (dt_sec <= 1e-6f) return;

  // 1. Wheel encoder displacements
  float d_left_rad = left_rad - s_prev_left_rad;
  float d_right_rad = right_rad - s_prev_right_rad;
  s_prev_left_rad = left_rad;
  s_prev_right_rad = right_rad;

  float d_left_mm = d_left_rad * WHEEL_RADIUS_MM;
  float d_right_mm = d_right_rad * WHEEL_RADIUS_MM;
  float d_center_mm = (d_left_mm + d_right_mm) / 2.0f;

  float omega_enc_rad_s = ((d_right_mm - d_left_mm) / TRACK_WIDTH_MM) / dt_sec;

  // 2. Gyro reading with bias compensation
  float raw_gyro_z = (gyro_rad_s != nullptr) ? gyro_rad_s[2] : 0.0f;
  float omega_gyro_rad_s = raw_gyro_z - s_gyro_bias_z;

  // 3. Stationary bias tracking
  float current_speed_mps = (d_center_mm / 1000.0f) / dt_sec;
  if (std::abs(current_speed_mps) < 0.005f && std::abs(omega_gyro_rad_s) < 0.02f) {
    // Robot is stationary: adaptively cancel gyro drift bias
    s_gyro_bias_z += 0.02f * (raw_gyro_z - s_gyro_bias_z);
    omega_gyro_rad_s = 0.0f;
  }

  // 4. Slip detection
  float slip_diff = std::abs(omega_gyro_rad_s - omega_enc_rad_s);
  s_pose.is_slipping = (slip_diff > 0.35f);  // > ~20 deg/s discrepancy

  // 5. Sensor fusion for yaw rate
  float effective_omega_rad_s;
  if (s_pose.is_slipping) {
    // Under slip, trust gyro 100%
    effective_omega_rad_s = omega_gyro_rad_s;
  } else {
    // Complementary blend: 80% gyro (responsive, zero-slip) + 20% encoder
    effective_omega_rad_s = 0.80f * omega_gyro_rad_s + 0.20f * omega_enc_rad_s;
  }

  // 6. Midpoint 2nd-order Runge-Kutta integration
  float delta_yaw_rad = effective_omega_rad_s * dt_sec;
  float current_yaw_rad = s_pose.yaw_deg * DEG_TO_RAD;
  float mid_yaw_rad = current_yaw_rad + (delta_yaw_rad / 2.0f);

  s_pose.x_mm += d_center_mm * std::cos(mid_yaw_rad);
  s_pose.y_mm += d_center_mm * std::sin(mid_yaw_rad);
  s_pose.yaw_deg = normalize_deg(s_pose.yaw_deg + (delta_yaw_rad * RAD_TO_DEG));

  s_pose.linear_vel_mps = current_speed_mps;
  s_pose.angular_vel_deg_s = effective_omega_rad_s * RAD_TO_DEG;
}

void pose_estimator_get_pose(PoseEstimate *pose) {
  if (pose != nullptr) {
    *pose = s_pose;
  }
}

void pose_estimator_set_position(float x_mm, float y_mm) {
  s_pose.x_mm = x_mm;
  s_pose.y_mm = y_mm;
}

void pose_estimator_set_heading(float yaw_deg) {
  s_pose.yaw_deg = normalize_deg(yaw_deg);
}
