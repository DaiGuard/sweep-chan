#include "maze_solver.h"
#include "maze_mapper.h"
#include <cstring>
#include <cstdio>

static SolverMode s_mode = SOLVER_MODE_EXPLORE;
static int s_target_col = 0;
static int s_target_row = 0;
static uint8_t s_potential[MAZE_ROWS][MAZE_COLS];

// Direction step offsets matching Direction enum
// DIR_NORTH = 0, DIR_EAST = 1, DIR_SOUTH = 2, DIR_WEST = 3
static const int D_COL[4] = { 0,  1,  0, -1};
static const int D_ROW[4] = { 1,  0, -1,  0};

void maze_solver_init(void) {
  s_mode = SOLVER_MODE_EXPLORE;
  s_target_col = 0;
  s_target_row = 0;
  std::memset(s_potential, 255, sizeof(s_potential));
}

void maze_solver_set_mode(SolverMode mode) {
  s_mode = mode;
}

void maze_solver_set_target(int col, int row) {
  s_target_col = col;
  s_target_row = row;
}

uint8_t maze_solver_get_potential(int col, int row) {
  if (col < 0 || col >= MAZE_COLS || row < 0 || row >= MAZE_ROWS) return 255;
  return s_potential[row][col];
}

struct QueueNode {
  int col;
  int row;
};

bool maze_solver_next_direction(int current_col, int current_row, Direction current_heading, Direction *next_dir) {
  if (current_col < 0 || current_col >= MAZE_COLS || current_row < 0 || current_row >= MAZE_ROWS || next_dir == nullptr) {
    return false;
  }

  // BFS distance and first step direction tracking
  int16_t dist[MAZE_ROWS][MAZE_COLS];
  Direction first_step[MAZE_ROWS][MAZE_COLS];
  for (int r = 0; r < MAZE_ROWS; ++r) {
    for (int c = 0; c < MAZE_COLS; ++c) {
      dist[r][c] = -1;
      first_step[r][c] = current_heading;
    }
  }

  // Ring buffer / queue for BFS (capacity 256 is safe since each cell visited at most once)
  QueueNode queue[MAZE_TOTAL_CELLS + 16];
  int head = 0;
  int tail = 0;

  dist[current_row][current_col] = 0;
  queue[tail++] = {current_col, current_row};

  // Preference ordering of relative turns to minimize unnecessary turns:
  // Forward (rel 0), Left (rel 1), Right (rel 3), Rear (rel 2)
  int rel_priority[4] = {0, 1, 3, 2};

  bool target_found = false;
  Direction chosen_dir = current_heading;

  while (head < tail) {
    QueueNode curr = queue[head++];

    // Check if curr is a target cell
    if (s_mode == SOLVER_MODE_EXPLORE) {
      // If we arrived at any unvisited cell (other than current start cell)
      if (!maze_mapper_is_visited(curr.col, curr.row) && (curr.col != current_col || curr.row != current_row)) {
        chosen_dir = first_step[curr.row][curr.col];
        target_found = true;
        break;
      }
    } else if (s_mode == SOLVER_MODE_GO_START) {
      if (curr.col == 0 && curr.row == 0 && (curr.col != current_col || curr.row != current_row)) {
        chosen_dir = first_step[curr.row][curr.col];
        target_found = true;
        break;
      }
    } else if (s_mode == SOLVER_MODE_GO_TARGET) {
      if (curr.col == s_target_col && curr.row == s_target_row && (curr.col != current_col || curr.row != current_row)) {
        chosen_dir = first_step[curr.row][curr.col];
        target_found = true;
        break;
      }
    }

    // Expand neighbors in priority order
    for (int i = 0; i < 4; ++i) {
      int rel = rel_priority[i];
      Direction dir;
      if (rel == 0) {
        dir = current_heading;
      } else if (rel == 1) {
        dir = static_cast<Direction>((static_cast<int>(current_heading) + 3) % 4);
      } else if (rel == 2) {
        dir = static_cast<Direction>((static_cast<int>(current_heading) + 2) % 4);
      } else {
        dir = static_cast<Direction>((static_cast<int>(current_heading) + 1) % 4);
      }

      // Check wall presence
      if (maze_mapper_has_wall(curr.col, curr.row, dir)) {
        continue;
      }

      int nc = curr.col + D_COL[static_cast<int>(dir)];
      int nr = curr.row + D_ROW[static_cast<int>(dir)];

      if (nc >= 0 && nc < MAZE_COLS && nr >= 0 && nr < MAZE_ROWS) {
        if (dist[nr][nc] == -1) {
          dist[nr][nc] = dist[curr.row][curr.col] + 1;
          // Determine first step from root
          if (curr.col == current_col && curr.row == current_row) {
            first_step[nr][nc] = dir;
          } else {
            first_step[nr][nc] = first_step[curr.row][curr.col];
          }
          queue[tail++] = {nc, nr};
        }
      }
    }
  }

  // Update debug potential map
  for (int r = 0; r < MAZE_ROWS; ++r) {
    for (int c = 0; c < MAZE_COLS; ++c) {
      s_potential[r][c] = (dist[r][c] >= 0 && dist[r][c] < 255) ? static_cast<uint8_t>(dist[r][c]) : 255;
    }
  }

  if (target_found) {
    *next_dir = chosen_dir;
    return true;
  }

  // If all cells are explored and mode is EXPLORE, return to start
  if (s_mode == SOLVER_MODE_EXPLORE) {
    s_mode = SOLVER_MODE_GO_START;
    return maze_solver_next_direction(current_col, current_row, current_heading, next_dir);
  }

  return false;
}
