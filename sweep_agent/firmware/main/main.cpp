#include <cstdio>
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "packet_def.h"

static const char *TAG = "sweep_agent_main";

extern "C" void app_main(void) {
  ESP_LOGI(TAG, "Starting sweep-chan agent on M5Stack CoreS3 Lite...");
  ESP_LOGI(TAG, "Protocol Magic: 0x%04X", SWEEP_PACKET_MAGIC);

  // TODO: Initialize NVS, WiFi, HAL (RS485, ADC, IMU, Camera, Servos)
  // TODO: Launch CommTask (Core 0), SensorTask, ControlTask, NavTask (Core 1)

  while (true) {
    vTaskDelay(pdMS_TO_TICKS(1000));
  }
}
