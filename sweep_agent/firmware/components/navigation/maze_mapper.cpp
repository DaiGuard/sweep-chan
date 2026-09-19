#include "maze_mapper.h"
#include <cstring>
#include <cstdio>

static uint8_t s_grid[MAZE_ROWS][MAZE_COLS];
static uint8_t s_open[MAZE_ROWS][MAZE_COLS];  // Confirmed open corridors

// Mapping direction turns
// Relative: Front = 0, Left = 1, Rear = 2, Right = 3
static Direction relative_to_cardinal(Direction heading, int rel) {
  if (rel == 0) {
    return heading;
  } else if (rel == 1) { // Left (CCW 90 deg)
    return static_cast<Direction>((static_cast<int>(heading) + 3) % 4);
  } else if (rel == 2) { // Rear (180 deg)
    return static_cast<Direction>((static_cast<int>(heading) + 2) % 4);
  } else if (rel == 3) { // Right (CW 90 deg)
    return static_cast<Direction>((static_cast<int>(heading) + 1) % 4);
  }
  return heading;
}

static Direction opposite_dir(Direction dir) {
  return static_cast<Direction>((static_cast<int>(dir) + 2) % 4);
}

static uint8_t dir_to_bit(Direction dir) {
  switch (dir) {
    case DIR_NORTH: return WALL_NORTH;
    case DIR_EAST:  return WALL_EAST;
    case DIR_SOUTH: return WALL_SOUTH;
    case DIR_WEST:  return WALL_WEST;
  }
  return 0;
}

void maze_mapper_init(void) {
  std::memset(s_grid, 0, sizeof(s_grid));
  std::memset(s_open, 0, sizeof(s_open));

  // Initialize perimeter walls (all boundary walls exist per course specifications)
  for (int c = 0; c < MAZE_COLS; ++c) {
    s_grid[0][c] |= WALL_SOUTH;               // South outer border
    s_grid[MAZE_ROWS - 1][c] |= WALL_NORTH;   // North outer border
  }
  for (int r = 0; r < MAZE_ROWS; ++r) {
    s_grid[r][0] |= WALL_WEST;                // West outer border
    s_grid[r][MAZE_COLS - 1] |= WALL_EAST;    // East outer border
  }
}

void maze_mapper_mark_traversed(int from_col, int from_row, Direction dir) {
  if (from_col < 0 || from_col >= MAZE_COLS || from_row < 0 || from_row >= MAZE_ROWS) return;

  uint8_t forward_bit = dir_to_bit(dir);
  uint8_t reverse_bit = dir_to_bit(opposite_dir(dir));

  // The passage that robot physically drove through is guaranteed to be open
  s_open[from_row][from_col] |= forward_bit;
  s_grid[from_row][from_col] &= ~forward_bit;

  int to_col = from_col;
  int to_row = from_row;
  if (dir == DIR_NORTH) to_row++;
  else if (dir == DIR_EAST) to_col++;
  else if (dir == DIR_SOUTH) to_row--;
  else if (dir == DIR_WEST) to_col--;

  if (to_col >= 0 && to_col < MAZE_COLS && to_row >= 0 && to_row < MAZE_ROWS) {
    s_open[to_row][to_col] |= reverse_bit;
    s_grid[to_row][to_col] &= ~reverse_bit;
  }
}

static void apply_wall_observation(int col, int row, Direction dir, float dist_mm) {
  const float WALL_THRESH_MM = 100.0f;
  const float OPEN_THRESH_MM = 130.0f;

  uint8_t bit = dir_to_bit(dir);
  uint8_t opp_bit = dir_to_bit(opposite_dir(dir));

  int nc = col;
  int nr = row;
  if (dir == DIR_NORTH) nr++;
  else if (dir == DIR_EAST) nc++;
  else if (dir == DIR_SOUTH) nr--;
  else if (dir == DIR_WEST) nc--;

  bool has_neighbor = (nc >= 0 && nc < MAZE_COLS && nr >= 0 && nr < MAZE_ROWS);

  // If already confirmed open, never place wall
  if (s_open[row][col] & bit) {
    return;
  }

  if (dist_mm < WALL_THRESH_MM) {
    s_grid[row][col] |= bit;
    if (has_neighbor) {
      s_grid[nr][nc] |= opp_bit;
    }
  } else if (dist_mm > OPEN_THRESH_MM) {
    // Confirmed open passage: clear any false wall and record open status
    s_open[row][col] |= bit;
    s_grid[row][col] &= ~bit;
    if (has_neighbor) {
      s_open[nr][nc] |= opp_bit;
      s_grid[nr][nc] &= ~opp_bit;
    }
  }
}

void maze_mapper_update(int col, int row, Direction heading, const float wall_dist_mm[4]) {
  if (col < 0 || col >= MAZE_COLS || row < 0 || row >= MAZE_ROWS) return;

  // Mark current cell as visited
  s_grid[row][col] |= CELL_VISITED;

  if (wall_dist_mm == nullptr) return;

  // 1. Front wall
  Direction front_dir = relative_to_cardinal(heading, 0);
  apply_wall_observation(col, row, front_dir, wall_dist_mm[0]);

  // 2. Left wall
  Direction left_dir = relative_to_cardinal(heading, 1);
  apply_wall_observation(col, row, left_dir, wall_dist_mm[1]);

  // 3. Right wall
  Direction right_dir = relative_to_cardinal(heading, 3);
  apply_wall_observation(col, row, right_dir, wall_dist_mm[2]);
}

uint8_t maze_mapper_get_cell(int col, int row) {
  if (col < 0 || col >= MAZE_COLS || row < 0 || row >= MAZE_ROWS) return 0xFF;
  return s_grid[row][col];
}

bool maze_mapper_has_wall(int col, int row, Direction dir) {
  if (col < 0 || col >= MAZE_COLS || row < 0 || row >= MAZE_ROWS) return true;
  return (s_grid[row][col] & dir_to_bit(dir)) != 0;
}

bool maze_mapper_is_visited(int col, int row) {
  if (col < 0 || col >= MAZE_COLS || row < 0 || row >= MAZE_ROWS) return false;
  return (s_grid[row][col] & CELL_VISITED) != 0;
}

int maze_mapper_get_visited_count(void) {
  int count = 0;
  for (int r = 0; r < MAZE_ROWS; ++r) {
    for (int c = 0; c < MAZE_COLS; ++c) {
      if (s_grid[r][c] & CELL_VISITED) {
        count++;
      }
    }
  }
  return count;
}
