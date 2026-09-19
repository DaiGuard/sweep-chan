idf_component_register(
    SRCS "odometry.cpp" "pose_estimator.cpp"
    INCLUDE_DIRS "include"
    REQUIRES esp_common
)
