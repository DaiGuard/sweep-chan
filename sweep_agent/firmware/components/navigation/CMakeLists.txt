idf_component_register(
    SRCS "maze_mapper.cpp" "maze_solver.cpp"
    INCLUDE_DIRS "include"
    REQUIRES odometry
)
