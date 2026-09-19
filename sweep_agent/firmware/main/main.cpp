#include <cstdio>
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "agent_hal.h"
#include "odometry.h"
#include "motion_controller.h"
#include "maze_types.h"
#include "maze_mapper.h"
#include "maze_solver.h"
#include "packet_def.h"

static const char *TAG = "sweep_agent_main";

static float s_latest_wall_dist[4] = {250.0f, 250.0f, 250.0f, 250.0f};

static void sensor_task(void *arg) {
  ESP_LOGI(TAG, "SensorTask started (100Hz)...");
  float left_rad = 0.0f, right_rad = 0.0f, left_vel = 0.0f, right_vel = 0.0f;
  float gyro[3] = {0}, accel[3] = {0}, yaw_deg = 0.0f;

  while (true) {
    agent_hal_encoder_read(&left_rad, &right_rad, &left_vel, &right_vel);
    agent_hal_imu_read(gyro, accel, &yaw_deg);
    agent_hal_wall_sensors_read(s_latest_wall_dist);

    odometry_update_imu(left_rad, right_rad, gyro, accel, 0.010f);

    vTaskDelay(pdMS_TO_TICKS(10));  // 100Hz
  }
}

static void control_task(void *arg) {
  ESP_LOGI(TAG, "ControlTask started (50Hz)...");
  uint32_t step = 0;

  while (true) {
    step++;
    RobotPose pose;
    odometry_get_pose(&pose);

    motion_update(&pose, s_latest_wall_dist, 0.020f);

    if (step % 50 == 0) {
      ESP_LOGI(TAG, "[Pose] Pos: (%5.1f, %5.1f) mm | Yaw: %5.1f deg | Wall: [F=%4.0f, L=%4.0f, R=%4.0f] mm",
               pose.x_mm, pose.y_mm, pose.yaw_deg,
               s_latest_wall_dist[0], s_latest_wall_dist[1], s_latest_wall_dist[2]);
    }

    vTaskDelay(pdMS_TO_TICKS(20));  // 50Hz
  }
}

static void nav_task(void *arg) {
  ESP_LOGI(TAG, "NavTask started (Autonomous Flood Fill Exploration)...");

  // Wait 0.5s for simulator startup and sensor stabilization
  vTaskDelay(pdMS_TO_TICKS(500));

  maze_mapper_init();
  maze_solver_init();

  int current_col = 0;
  int current_row = 0;
  Direction current_heading = DIR_EAST;

  odometry_init(90.0f, 90.0f, 0.0f);
  motion_controller_init();
  motion_align_to_grid(current_col, current_row, static_cast<int>(current_heading), s_latest_wall_dist);

  int step_count = 0;
  const int MAX_STEPS = 120;

  while (step_count < MAX_STEPS) {
    step_count++;

    // 1. Update wall mapping at current stable, aligned cell position
    maze_mapper_update(current_col, current_row, current_heading, s_latest_wall_dist);

    int visited = maze_mapper_get_visited_count();
    ESP_LOGI(TAG, "=== Step %d: Cell (%d, %d) Heading %d | Visited: %d/%d cells ===",
             step_count, current_col, current_row, static_cast<int>(current_heading), visited, MAZE_TOTAL_CELLS);

    // 2. Solve next cardinal direction using Flood Fill
    Direction next_dir;
    if (!maze_solver_next_direction(current_col, current_row, current_heading, &next_dir)) {
      ESP_LOGI(TAG, "All reachable cells visited or trapped! Exploration finished.");
      break;
    }

    // 3. Turn robot toward next direction
    // DIR_NORTH=0, DIR_EAST=1, DIR_SOUTH=2, DIR_WEST=3
    int dir_diff = (static_cast<int>(next_dir) - static_cast<int>(current_heading) + 4) % 4;
    // dir_diff: 0 = straight, 1 = CW 90 (right), 2 = 180 (turn around), 3 = CCW 90 (left)
    if (dir_diff == 1) {
      ESP_LOGI(TAG, ">>> Turn Right 90 deg (dir %d -> %d)", static_cast<int>(current_heading), static_cast<int>(next_dir));
      motion_turn(-90.0f, 150.0f);
      while (!motion_is_completed()) {
        vTaskDelay(pdMS_TO_TICKS(20));
      }
      vTaskDelay(pdMS_TO_TICKS(40));
    } else if (dir_diff == 3) {
      ESP_LOGI(TAG, ">>> Turn Left 90 deg (dir %d -> %d)", static_cast<int>(current_heading), static_cast<int>(next_dir));
      motion_turn(90.0f, 150.0f);
      while (!motion_is_completed()) {
        vTaskDelay(pdMS_TO_TICKS(20));
      }
      vTaskDelay(pdMS_TO_TICKS(40));
    } else if (dir_diff == 2) {
      ESP_LOGI(TAG, ">>> Turn Around 180 deg (dir %d -> %d)", static_cast<int>(current_heading), static_cast<int>(next_dir));
      motion_turn(180.0f, 150.0f);
      while (!motion_is_completed()) {
        vTaskDelay(pdMS_TO_TICKS(20));
      }
      vTaskDelay(pdMS_TO_TICKS(40));
    }

    current_heading = next_dir;

    int prev_col = current_col;
    int prev_row = current_row;

    // 4. Move forward 1 cell (180mm)
    ESP_LOGI(TAG, ">>> Move Forward 180mm into next cell...");
    motion_move_forward(180.0f, 0.22f);
    while (!motion_is_completed()) {
      vTaskDelay(pdMS_TO_TICKS(20));
    }

    // Stabilize after forward movement
    vTaskDelay(pdMS_TO_TICKS(50));

    float traveled = motion_get_traveled_distance();
    if (traveled >= 120.0f) {
      // 5. Successfully entered next cell
      switch (current_heading) {
        case DIR_NORTH: current_row++; break;
        case DIR_EAST:  current_col++; break;
        case DIR_SOUTH: current_row--; break;
        case DIR_WEST:  current_col--; break;
      }

      // 6. Guarantee that traversed path is marked as open
      maze_mapper_mark_traversed(prev_col, prev_row, current_heading);

      // 7. Align odometry to grid cell center and cardinal yaw
      motion_align_to_grid(current_col, current_row, static_cast<int>(current_heading), s_latest_wall_dist);
    } else {
      ESP_LOGW(TAG, "Forward motion aborted early (traveled only %.1f mm). Remaining in cell (%d, %d)",
               traveled, current_col, current_row);
      // Remap current cell walls to detect unforeseen obstacle
      maze_mapper_update(current_col, current_row, current_heading, s_latest_wall_dist);
    }

    // Give HAL/sensor loop time to settle with snapped pose
    vTaskDelay(pdMS_TO_TICKS(50));
  }

  ESP_LOGI(TAG, "NavTask completed %d steps. Exploration completed!", step_count);
  motion_stop();

  while (true) {
    vTaskDelay(pdMS_TO_TICKS(1000));
  }
}

extern "C" void app_main(void) {
  ESP_LOGI(TAG, "==================================================");
  ESP_LOGI(TAG, " Starting sweep-chan agent on Linux / CoreS3 Lite ");
  ESP_LOGI(TAG, " Protocol Magic: 0x%04X, IPC Magic: 0x53574950   ", SWEEP_PACKET_MAGIC);
  ESP_LOGI(TAG, "==================================================");

  if (!agent_hal_init()) {
    ESP_LOGE(TAG, "Failed to initialize Agent HAL! Exiting...");
    return;
  }

  odometry_init(90.0f, 90.0f, 0.0f);
  motion_controller_init();

  xTaskCreate(sensor_task, "sensor_task", 4096, nullptr, 5, nullptr);
  xTaskCreate(control_task, "control_task", 4096, nullptr, 4, nullptr);
  xTaskCreate(nav_task, "nav_task", 4096, nullptr, 3, nullptr);

  while (true) {
    vTaskDelay(pdMS_TO_TICKS(1000));
  }
}
