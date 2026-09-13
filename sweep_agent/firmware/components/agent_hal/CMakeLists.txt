idf_component_register(
    SRCS "agent_hal_sim.cpp"
    INCLUDE_DIRS "include" "${CMAKE_CURRENT_SOURCE_DIR}/../../../../sweep_common/protocol"
    REQUIRES esp_common protocol
)
