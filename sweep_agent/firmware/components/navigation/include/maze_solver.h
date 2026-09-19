#ifndef SWEEP_AGENT_FIRMWARE_COMPONENTS_NAVIGATION_INCLUDE_MAZE_SOLVER_H_
#define SWEEP_AGENT_FIRMWARE_COMPONENTS_NAVIGATION_INCLUDE_MAZE_SOLVER_H_

#include <stdbool.h>
#include <stdint.h>
#include "maze_types.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
  SOLVER_MODE_EXPLORE = 0,   // Prioritize unvisited cells (flood fill to all !visited)
  SOLVER_MODE_GO_START,      // Return to start cell (0, 0)
  SOLVER_MODE_GO_TARGET      // Go to specific cell (target_col, target_row)
} SolverMode;

/**
 * @brief Initialize maze solver structures.
 */
void maze_solver_init(void);

/**
 * @brief Set solver goal mode.
 */
void maze_solver_set_mode(SolverMode mode);

/**
 * @brief Set target cell when mode is SOLVER_MODE_GO_TARGET.
 */
void maze_solver_set_target(int col, int row);

/**
 * @brief Compute next optimal cardinal direction using Flood Fill wavefront propagation.
 * 
 * @param current_col Current robot column (0..15)
 * @param current_row Current robot row (0..7)
 * @param current_heading Current robot cardinal heading
 * @param[out] next_dir Computed optimal next cardinal direction
 * @return true if a valid move was found, false if trapped or target already reached
 */
bool maze_solver_next_direction(int current_col, int current_row, Direction current_heading, Direction *next_dir);

/**
 * @brief Get distance potential value at specified cell.
 */
uint8_t maze_solver_get_potential(int col, int row);

#ifdef __cplusplus
}
#endif

#endif  // SWEEP_AGENT_FIRMWARE_COMPONENTS_NAVIGATION_INCLUDE_MAZE_SOLVER_H_
