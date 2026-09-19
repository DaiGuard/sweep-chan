#ifndef SWEEP_AGENT_FIRMWARE_COMPONENTS_NAVIGATION_INCLUDE_MAZE_MAPPER_H_
#define SWEEP_AGENT_FIRMWARE_COMPONENTS_NAVIGATION_INCLUDE_MAZE_MAPPER_H_

#include <stdbool.h>
#include <stdint.h>
#include "maze_types.h"

#ifdef __cplusplus
extern "C" {
#endif

/**
 * @brief Initialize maze mapper with perimeter boundaries and visited status.
 */
void maze_mapper_init(void);

/**
 * @brief Update wall map at current cell using 4-channel wall distance sensors and current heading.
 * Automatically updates symmetrical walls in neighboring cells.
 * 
 * @param col Current column (0..15)
 * @param row Current row (0..7)
 * @param heading Current robot cardinal direction
 * @param wall_dist_mm [0]=Front, [1]=Left, [2]=Right, [3]=Front-Left distance readings in mm
 */
void maze_mapper_update(int col, int row, Direction heading, const float wall_dist_mm[4]);

/**
 * @brief Get wall bitmask for specified cell.
 */
uint8_t maze_mapper_get_cell(int col, int row);

/**
 * @brief Check if a wall exists in specified cardinal direction from (col, row).
 */
bool maze_mapper_has_wall(int col, int row, Direction dir);

/**
 * @brief Check if cell has been visited.
 */
bool maze_mapper_is_visited(int col, int row);

/**
 * @brief Mark an open corridor between adjacent cells from robot actual traversal.
 * Guarantees that walls will never be falsely placed between traversed cells.
 */
void maze_mapper_mark_traversed(int from_col, int from_row, Direction dir);

/**
 * @brief Count total number of visited cells.
 */
int maze_mapper_get_visited_count(void);

#ifdef __cplusplus
}
#endif

#endif  // SWEEP_AGENT_FIRMWARE_COMPONENTS_NAVIGATION_INCLUDE_MAZE_MAPPER_H_
