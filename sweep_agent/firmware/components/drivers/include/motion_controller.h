#ifndef SWEEP_AGENT_FIRMWARE_COMPONENTS_DRIVERS_INCLUDE_MOTION_CONTROLLER_H_
#define SWEEP_AGENT_FIRMWARE_COMPONENTS_DRIVERS_INCLUDE_MOTION_CONTROLLER_H_

#include <stdbool.h>
#include <stdint.h>
#include "odometry.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
  MOTION_IDLE = 0,
  MOTION_FORWARD,
  MOTION_TURN_LEFT,
  MOTION_TURN_RIGHT,
  MOTION_TURN_180,
  MOTION_STOPPING
} MotionState;

/**
 * @brief Initialize motion controller.
 */
void motion_controller_init(void);

/**
 * @brief Command robot to move forward by target distance in mm.
 * 
 * @param dist_mm Target forward distance (e.g. 180.0 mm for 1 cell)
 * @param speed_mps Target linear speed (e.g. 0.2 m/s)
 */
void motion_move_forward(float dist_mm, float speed_mps);

/**
 * @brief Command robot to turn relative heading in degrees (+CCW, -CW).
 * 
 * @param angle_deg Target relative turn angle (e.g. +90.0 for left, -90.0 for right)
 * @param speed_deg_s Angular speed in deg/s (e.g. 90.0 deg/s)
 */
void motion_turn(float angle_deg, float speed_deg_s);

/**
 * @brief Stop robot movement.
 */
void motion_stop(void);

/**
 * @brief Check if current motion action is completed.
 */
bool motion_is_completed(void);

/**
 * @brief Update motion control loop (call periodically at 50Hz).
 * Computes wheel velocity commands and applies to HAL with wall-centering feedback.
 * 
 * @param current_pose Current estimated robot pose from odometry
 * @param wall_dist_mm Current 4-channel wall distance readings [mm]
 * @param dt_sec Time elapsed since last update in seconds
 */
void motion_update(const RobotPose *current_pose, const float wall_dist_mm[4], float dt_sec);

#ifdef __cplusplus
}
#endif

#endif  // SWEEP_AGENT_FIRMWARE_COMPONENTS_DRIVERS_INCLUDE_MOTION_CONTROLLER_H_
