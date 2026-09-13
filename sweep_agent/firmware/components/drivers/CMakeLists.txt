idf_component_register(
    SRCS "motion_controller.cpp"
    INCLUDE_DIRS "include"
    REQUIRES esp_common agent_hal odometry
)
