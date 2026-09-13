cmake_minimum_required(VERSION 3.16)

# Include common protocol directory for packet_def.h
set(EXTRA_COMPONENT_DIRS 
    "${CMAKE_CURRENT_LIST_DIR}/components"
    "${CMAKE_CURRENT_LIST_DIR}/../../sweep_common/protocol"
)

include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(sweep_agent_firmware)
