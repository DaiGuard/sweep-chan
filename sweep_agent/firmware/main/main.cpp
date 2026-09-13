#include <cstdio>
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "agent_hal.h"
#include "odometry.h"
#include "motion_controller.h"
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

    odometry_update(left_rad, right_rad, yaw_deg, 0.010f);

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
  ESP_LOGI(TAG, "NavTask started (Autonomous sequence)...");

  // Wait 0.5 seconds for simulator startup and sensor stabilization
  vTaskDelay(pdMS_TO_TICKS(500));

  // Sequence: Step 1: Move forward 180mm (1 cell)
  ESP_LOGI(TAG, ">>> Action 1: Move Forward 180mm (1 cell)...");
  motion_move_forward(180.0f, 0.15f);
  while (!motion_is_completed()) {
    vTaskDelay(pdMS_TO_TICKS(50));
  }
  vTaskDelay(pdMS_TO_TICKS(500));

  // Step 2: Turn Left 90 deg
  ESP_LOGI(TAG, ">>> Action 2: Turn Left 90 deg...");
  motion_turn(90.0f, 90.0f);
  while (!motion_is_completed()) {
    vTaskDelay(pdMS_TO_TICKS(50));
  }
  vTaskDelay(pdMS_TO_TICKS(500));

  // Step 3: Move forward 180mm
  ESP_LOGI(TAG, ">>> Action 3: Move Forward 180mm...");
  motion_move_forward(180.0f, 0.15f);
  while (!motion_is_completed()) {
    vTaskDelay(pdMS_TO_TICKS(50));
  }
  vTaskDelay(pdMS_TO_TICKS(500));

  ESP_LOGI(TAG, ">>> Autonomous Motion Sequence Completed successfully!");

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

  // SW corner start center is (90.0mm, 90.0mm, heading East=0 deg)
  odometry_init(90.0f, 90.0f, 0.0f);
  motion_controller_init();

  xTaskCreate(sensor_task, "sensor_task", 4096, nullptr, 5, nullptr);
  xTaskCreate(control_task, "control_task", 4096, nullptr, 4, nullptr);
  xTaskCreate(nav_task, "nav_task", 4096, nullptr, 3, nullptr);

  while (true) {
    vTaskDelay(pdMS_TO_TICKS(1000));
  }
}
