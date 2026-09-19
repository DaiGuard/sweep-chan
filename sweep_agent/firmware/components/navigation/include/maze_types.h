#ifndef SWEEP_AGENT_FIRMWARE_COMPONENTS_NAVIGATION_INCLUDE_MAZE_TYPES_H_
#define SWEEP_AGENT_FIRMWARE_COMPONENTS_NAVIGATION_INCLUDE_MAZE_TYPES_H_

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define MAZE_COLS 16
#define MAZE_ROWS 8
#define MAZE_TOTAL_CELLS (MAZE_COLS * MAZE_ROWS)
#define CELL_SIZE_MM 180.0f

// Cardinal Directions
typedef enum {
  DIR_NORTH = 0,  // +Y (heading ~ 90 deg)
  DIR_EAST  = 1,  // +X (heading ~ 0 deg)
  DIR_SOUTH = 2,  // -Y (heading ~ 270 / -90 deg)
  DIR_WEST  = 3   // -X (heading ~ 180 deg)
} Direction;

// Wall bitmasks matching course_specs.md
#define WALL_NORTH    0x01
#define WALL_EAST     0x02
#define WALL_SOUTH    0x04
#define WALL_WEST     0x08
#define CELL_VISITED  0x80

#ifdef __cplusplus
}
#endif

#endif  // SWEEP_AGENT_FIRMWARE_COMPONENTS_NAVIGATION_INCLUDE_MAZE_TYPES_H_
