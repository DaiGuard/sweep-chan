idf_component_register(
    SRCS "main.cpp"
    INCLUDE_DIRS "." "${CMAKE_CURRENT_SOURCE_DIR}/../../../sweep_common/protocol"
    REQUIRES freertos esp_timer agent_hal protocol odometry drivers navigation
)
