#include "motion_controller.h"
#include "agent_hal.h"
#include <cmath>
#include <cstdio>

static const float WHEEL_RADIUS_M = 0.020f;
static const float TRACK_WIDTH_M  = 0.090f;

static MotionState s_state = MOTION_IDLE;
static float s_start_x = 0.0f;
static float s_start_y = 0.0f;
static float s_target_dist_mm = 0.0f;
static float s_target_speed_mps = 0.15f;
static float s_traveled_dist_mm = 0.0f;

static float s_start_yaw_deg = 0.0f;
static float s_target_turn_deg = 0.0f;
static float s_turn_speed_deg_s = 90.0f;

static bool s_completed = true;

// Wall centering control parameters
static const float WALL_NOMINAL_DIST_MM = 45.0f;  // Ideal distance from side wall to robot center
static const float WALL_KP = 0.003f;             // Proportional gain for wall centering

void motion_controller_init(void) {
  s_state = MOTION_IDLE;
  s_completed = true;
  agent_hal_motor_set_velocity(0.0f, 0.0f);
}

void motion_move_forward(float dist_mm, float speed_mps) {
  RobotPose pose;
  odometry_get_pose(&pose);

  s_start_x = pose.x_mm;
  s_start_y = pose.y_mm;
  s_start_yaw_deg = pose.yaw_deg;
  s_traveled_dist_mm = 0.0f;
  s_target_dist_mm = dist_mm;
  s_target_speed_mps = speed_mps;

  s_state = MOTION_FORWARD;
  s_completed = false;
}

void motion_turn(float angle_deg, float speed_deg_s) {
  RobotPose pose;
  odometry_get_pose(&pose);

  s_start_yaw_deg = pose.yaw_deg;
  s_target_turn_deg = angle_deg;
  s_turn_speed_deg_s = speed_deg_s;

  if (angle_deg > 0) {
    s_state = MOTION_TURN_LEFT;
  } else {
    s_state = MOTION_TURN_RIGHT;
  }
  s_completed = false;
}

void motion_stop(void) {
  s_state = MOTION_IDLE;
  s_completed = true;
  agent_hal_motor_set_velocity(0.0f, 0.0f);
}

bool motion_is_completed(void) {
  return s_completed;
}

float motion_get_traveled_distance(void) {
  return s_traveled_dist_mm;
}

static float normalize_angle_deg(float a) {
  while (a > 180.0f) a -= 360.0f;
  while (a < -180.0f) a += 360.0f;
  return a;
}

void motion_update(const RobotPose *current_pose, const float wall_dist_mm[4], float dt_sec) {
  if (s_completed || current_pose == nullptr) {
    agent_hal_motor_set_velocity(0.0f, 0.0f);
    return;
  }

  switch (s_state) {
    case MOTION_FORWARD: {
      // 1. Calculate distance traveled since start of command
      float dx = current_pose->x_mm - s_start_x;
      float dy = current_pose->y_mm - s_start_y;
      float traveled_mm = std::hypot(dx, dy);
      s_traveled_dist_mm = traveled_mm;

      // Check for obstacle collision prevention (Front wall < 40mm)
      if (wall_dist_mm && wall_dist_mm[0] < 40.0f && traveled_mm > 20.0f) {
        printf("[Motion] Front wall detected close (%4.0f mm)! Stopping forward.\n", wall_dist_mm[0]);
        s_state = MOTION_IDLE;
        s_completed = true;
        agent_hal_motor_set_velocity(0.0f, 0.0f);
        break;
      }

      // 2. Check if reached target distance
      if (traveled_mm >= s_target_dist_mm) {
        s_state = MOTION_IDLE;
        s_completed = true;
        agent_hal_motor_set_velocity(0.0f, 0.0f);
        break;
      }

      // 3. Differential steering: Dual-wall centering + Heading hold
      float steer_correction = 0.0f;
      bool centered = false;

      if (wall_dist_mm) {
        float left_dist = wall_dist_mm[1];
        float right_dist = wall_dist_mm[2];

        bool has_left = (left_dist < 100.0f);
        bool has_right = (right_dist < 100.0f);

        if (has_left && has_right) {
          // Centering between two walls: error = left - right
          float error = left_dist - right_dist;
          steer_correction = -error * WALL_KP;
          centered = true;
        }
      }

      if (!centered) {
        // Heading hold: keep robot strictly aligned with initial corridor direction
        float yaw_error = normalize_angle_deg(current_pose->yaw_deg - s_start_yaw_deg);
        const float HEADING_KP = 0.05f;
        steer_correction = yaw_error * HEADING_KP;
      }

      // Linear speed [m/s] to wheel angular speed [rad/s]
      float base_rad_s = s_target_speed_mps / WHEEL_RADIUS_M;
      float left_rad_s = base_rad_s - steer_correction;
      float right_rad_s = base_rad_s + steer_correction;

      agent_hal_motor_set_velocity(left_rad_s, right_rad_s);
      break;
    }

    case MOTION_TURN_LEFT:
    case MOTION_TURN_RIGHT: {
      // Relative yaw change
      float turned_deg = normalize_angle_deg(current_pose->yaw_deg - s_start_yaw_deg);
      float remaining_deg = s_target_turn_deg - turned_deg;

      if (std::abs(remaining_deg) < 2.5f ||
          (s_target_turn_deg > 0 && turned_deg >= s_target_turn_deg) ||
          (s_target_turn_deg < 0 && turned_deg <= s_target_turn_deg)) {
        s_state = MOTION_IDLE;
        s_completed = true;
        agent_hal_motor_set_velocity(0.0f, 0.0f);
        break;
      }

      float turn_rad_s = (s_turn_speed_deg_s * (static_cast<float>(M_PI) / 180.0f)) * (TRACK_WIDTH_M / 2.0f) / WHEEL_RADIUS_M;
      if (s_target_turn_deg > 0) {
        // Turn Left: left wheel backward, right wheel forward
        agent_hal_motor_set_velocity(-turn_rad_s, turn_rad_s);
      } else {
        // Turn Right: left wheel forward, right wheel backward
        agent_hal_motor_set_velocity(turn_rad_s, -turn_rad_s);
      }
      break;
    }

    default:
      agent_hal_motor_set_velocity(0.0f, 0.0f);
      s_completed = true;
      break;
  }
}

void motion_align_to_grid(int col, int row, int heading_dir, const float wall_dist_mm[4]) {
  float nominal_x = col * 180.0f + 90.0f;
  float nominal_y = row * 180.0f + 90.0f;
  float nominal_yaw = 0.0f;

  switch (heading_dir) {
    case 0: nominal_yaw = 90.0f; break;   // NORTH (+Y)
    case 1: nominal_yaw = 0.0f; break;    // EAST (+X)
    case 2: nominal_yaw = -90.0f; break;  // SOUTH (-Y)
    case 3: nominal_yaw = 180.0f; break;  // WEST (-X)
    default: break;
  }

  // Snap odometry to exact cell center and cardinal yaw
  odometry_set_position(nominal_x, nominal_y);
  odometry_set_heading(nominal_yaw);
}

