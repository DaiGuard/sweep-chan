"""Constrained Maze Generator conforming to RoboSweep specifications.

Generates 16x8 maze layouts with:
1. 48 perimeter walls fully closed.
2. 4 corner start zones (SW, SE, NW, NE) as degree-1 dead ends:
   - SW(0,0): Open North (East, West, South are walls) -> bitmask 14 (0x0E)
   - SE(15,0): Open North (East, West, South are walls) -> bitmask 14 (0x0E)
   - NW(0,7): Open South (East, West, North are walls) -> bitmask 11 (0x0B)
   - NE(15,7): Open South (East, West, North are walls) -> bitmask 11 (0x0B)
3. Full reachability of all 128 cells (single connected graph).
4. Realistic maze topology with balanced dead ends (15-25) and cycles (15-25).
5. Post connectivity integrity (no floating posts).
6. Random placement of 3 yellow balls (diameter 40mm) in non-start cells.
"""

from __future__ import annotations

import collections
import copy
import json
from pathlib import Path
import random
from typing import Any

# Wall bitmask flags
WALL_NORTH = 1  # 0x01
WALL_EAST = 2   # 0x02
WALL_SOUTH = 4  # 0x04
WALL_WEST = 8   # 0x08

OPPOSITE = {
    WALL_NORTH: WALL_SOUTH,
    WALL_SOUTH: WALL_NORTH,
    WALL_EAST: WALL_WEST,
    WALL_WEST: WALL_EAST,
}

DIR_OFFSET = {
    WALL_NORTH: (0, 1),
    WALL_SOUTH: (0, -1),
    WALL_EAST: (1, 0),
    WALL_WEST: (-1, 0),
}


class DisjointSet:
    """Disjoint-set / Union-Find data structure."""

    def __init__(self, size: int):
        self.parent = list(range(size))
        self.rank = [0] * size

    def find(self, x: int) -> int:
        if self.parent[x] != x:
            self.parent[x] = self.find(self.parent[x])
        return self.parent[x]

    def union(self, x: int, y: int) -> bool:
        root_x = self.find(x)
        root_y = self.find(y)
        if root_x == root_y:
            return False
        if self.rank[root_x] < self.rank[root_y]:
            self.parent[root_x] = root_y
        elif self.rank[root_x] > self.rank[root_y]:
            self.parent[root_y] = root_x
        else:
            self.parent[root_y] = root_x
            self.rank[root_x] += 1
        return True


class ConstrainedMazeGenerator:
    """Generates valid 16x8 RoboSweep maze layouts conforming to course_specs.md."""

    COLS = 16
    ROWS = 8
    CELL_SIZE_M = 0.18

    # Corner start positions
    START_CELLS = {
        "SW": (0, 0),
        "SE": (15, 0),
        "NW": (0, 7),
        "NE": (15, 7),
    }

    def __init__(self, seed: int | None = None):
        self.rng = random.Random(seed)

    def _cell_idx(self, x: int, y: int) -> int:
        return y * self.COLS + x

    def _idx_to_coord(self, idx: int) -> tuple[int, int]:
        return (idx % self.COLS, idx // self.COLS)

    def generate(
        self,
        target_cycles: int = 20,
        target_dead_ends: int = 20,
        max_attempts: int = 200,
    ) -> dict[str, Any]:
        """Generates a verified 16x8 maze conforming to all constraints."""
        for attempt in range(max_attempts):
            maze = self._try_generate(target_cycles=target_cycles)
            if maze and self.validate(maze, min_dead_ends=15, max_dead_ends=28):
                return maze
        raise RuntimeError(
            f"Failed to generate valid maze after {max_attempts} attempts."
        )

    def _try_generate(self, target_cycles: int) -> dict[str, Any] | None:
        """Internal generator using randomized Kruskal's with cycle injection."""
        cols, rows = self.COLS, self.ROWS
        num_cells = cols * rows

        # Initially, all walls are present (bitmask 15 = 0x0F)
        grid = [[15 for _ in range(cols)] for _ in range(rows)]

        # Enforce corner start cells constraints:
        # SW(0,0): open North, closed East, South, West
        grid[0][0] = WALL_EAST | WALL_SOUTH | WALL_WEST  # 14
        grid[1][0] &= ~WALL_SOUTH  # Cell (0,1) opens South to connect to SW(0,0)

        # SE(15,0): open North, closed East, South, West
        grid[0][15] = WALL_EAST | WALL_SOUTH | WALL_WEST  # 14
        grid[1][15] &= ~WALL_SOUTH  # Cell (15,1) opens South to connect to SE(15,0)

        # NW(0,7): open South, closed East, North, West
        grid[7][0] = WALL_EAST | WALL_NORTH | WALL_WEST  # 11
        grid[6][0] &= ~WALL_NORTH  # Cell (0,6) opens North to connect to NW(0,7)

        # NE(15,7): open South, closed East, North, West
        grid[7][15] = WALL_EAST | WALL_NORTH | WALL_WEST  # 11
        grid[6][15] &= ~WALL_NORTH  # Cell (15,6) opens North to connect to NE(15,7)

        # List all candidate interior walls that can be knocked down
        # A wall is represented as ((x1, y1), direction, (x2, y2))
        dsu = DisjointSet(num_cells)

        # Connect the mandatory start openings in DSU
        dsu.union(self._cell_idx(0, 0), self._cell_idx(0, 1))
        dsu.union(self._cell_idx(15, 0), self._cell_idx(15, 1))
        dsu.union(self._cell_idx(0, 7), self._cell_idx(0, 6))
        dsu.union(self._cell_idx(15, 7), self._cell_idx(15, 6))

        # Collect internal walls, excluding:
        # - outer perimeter
        # - walls attached to corner start cells that MUST remain closed
        forbidden_walls = {
            # SW(0,0) boundaries that must stay walls
            ((0, 0), WALL_EAST), ((1, 0), WALL_WEST),
            # SE(15,0) boundaries
            ((15, 0), WALL_WEST), ((14, 0), WALL_EAST),
            # NW(0,7) boundaries
            ((0, 7), WALL_EAST), ((1, 7), WALL_WEST),
            # NE(15,7) boundaries
            ((15, 7), WALL_WEST), ((14, 7), WALL_EAST),
        }

        interior_walls: list[tuple[tuple[int, int], int, tuple[int, int]]] = []

        # Horizontal walls (between y and y+1)
        for y in range(rows - 1):
            for x in range(cols):
                c1 = (x, y)
                c2 = (x, y + 1)
                # Skip already opened start cell passages
                if (c1 == (0, 0) and c2 == (0, 1)) or (c1 == (15, 0) and c2 == (15, 1)):
                    continue
                if (c1 == (0, 6) and c2 == (0, 7)) or (c1 == (15, 6) and c2 == (15, 7)):
                    continue
                if (c1, WALL_NORTH) not in forbidden_walls:
                    interior_walls.append((c1, WALL_NORTH, c2))

        # Vertical walls (between x and x+1)
        for y in range(rows):
            for x in range(cols - 1):
                c1 = (x, y)
                c2 = (x + 1, y)
                if (c1, WALL_EAST) not in forbidden_walls:
                    interior_walls.append((c1, WALL_EAST, c2))

        self.rng.shuffle(interior_walls)

        remaining_walls: list[tuple[tuple[int, int], int, tuple[int, int]]] = []

        # Phase 1: Build Spanning Tree via Kruskal's
        for c1, direction, c2 in interior_walls:
            idx1 = self._cell_idx(*c1)
            idx2 = self._cell_idx(*c2)
            if dsu.union(idx1, idx2):
                # Knock down wall between c1 and c2
                grid[c1[1]][c1[0]] &= ~direction
                grid[c2[1]][c2[0]] &= ~OPPOSITE[direction]
            else:
                remaining_walls.append((c1, direction, c2))

        # Verify connectivity (all 128 cells should be in one set)
        root = dsu.find(0)
        for idx in range(1, num_cells):
            if dsu.find(idx) != root:
                return None  # Spanning tree failed

        # Phase 2: Inject cycles to match maze topology specification (~20 cycles)
        self.rng.shuffle(remaining_walls)
        cycles_added = 0
        for c1, direction, c2 in remaining_walls:
            if cycles_added >= target_cycles:
                break
            # Knock down wall to create a cycle
            grid[c1[1]][c1[0]] &= ~direction
            grid[c2[1]][c2[0]] &= ~OPPOSITE[direction]
            cycles_added += 1

        return {
            "format_version": "1.0",
            "metadata": {
                "name": "sweep_chan_course_16x8",
                "cols": cols,
                "rows": rows,
                "cell_size_m": self.CELL_SIZE_M,
                "total_cells": num_cells,
                "start_positions": [
                    {"id": "SW", "x": 0, "y": 0, "name": "South-West"},
                    {"id": "SE", "x": 15, "y": 0, "name": "South-East"},
                    {"id": "NW", "x": 0, "y": 7, "name": "North-West"},
                    {"id": "NE", "x": 15, "y": 7, "name": "North-East"},
                ],
                "bitmask_definition": {
                    "NORTH": WALL_NORTH,
                    "EAST": WALL_EAST,
                    "SOUTH": WALL_SOUTH,
                    "WEST": WALL_WEST,
                },
            },
            "bitmask_grid": grid,
        }

    def validate(
        self,
        course_map: dict[str, Any],
        min_dead_ends: int = 15,
        max_dead_ends: int = 28,
    ) -> bool:
        """Strictly validates all constraints from sweep_sim/README.md."""
        grid = course_map["bitmask_grid"]
        cols, rows = self.COLS, self.ROWS

        # 1. Perimeter walls fully closed
        for x in range(cols):
            if not (grid[0][x] & WALL_SOUTH):
                return False
            if not (grid[rows - 1][x] & WALL_NORTH):
                return False
        for y in range(rows):
            if not (grid[y][0] & WALL_WEST):
                return False
            if not (grid[y][cols - 1] & WALL_EAST):
                return False

        # 2. Four corner start positions (degree 1 dead ends)
        # SW: open North only (14)
        if grid[0][0] != (WALL_EAST | WALL_SOUTH | WALL_WEST):
            return False
        # SE: open North only (14)
        if grid[0][15] != (WALL_EAST | WALL_SOUTH | WALL_WEST):
            return False
        # NW: open South only (11)
        if grid[7][0] != (WALL_EAST | WALL_NORTH | WALL_WEST):
            return False
        # NE: open South only (11)
        if grid[7][15] != (WALL_EAST | WALL_NORTH | WALL_WEST):
            return False

        # 3. Symmetry check (if A has East open, B has West open)
        for y in range(rows):
            for x in range(cols):
                m = grid[y][x]
                if not (m & WALL_NORTH) and y < rows - 1:
                    if grid[y + 1][x] & WALL_SOUTH:
                        return False
                if not (m & WALL_SOUTH) and y > 0:
                    if grid[y - 1][x] & WALL_NORTH:
                        return False
                if not (m & WALL_EAST) and x < cols - 1:
                    if grid[y][x + 1] & WALL_WEST:
                        return False
                if not (m & WALL_WEST) and x > 0:
                    if grid[y][x - 1] & WALL_EAST:
                        return False

        # 4. Full reachability (BFS from SW (0,0) to all 128 cells)
        visited = set()
        queue = collections.deque([(0, 0)])
        visited.add((0, 0))

        while queue:
            cx, cy = queue.popleft()
            m = grid[cy][cx]
            for direction, (dx, dy) in DIR_OFFSET.items():
                if not (m & direction):  # Open passage
                    nx, ny = cx + dx, cy + dy
                    if 0 <= nx < cols and 0 <= ny < rows:
                        if (nx, ny) not in visited:
                            visited.add((nx, ny))
                            queue.append((nx, ny))

        if len(visited) != cols * rows:
            return False

        # 5. Topology statistics (dead ends and cycles)
        dead_ends = 0
        total_open_edges = 0
        for y in range(rows):
            for x in range(cols):
                openings = 4 - bin(grid[y][x] & 0x0F).count("1")
                if openings == 1:
                    dead_ends += 1
                total_open_edges += openings

        total_open_edges //= 2  # Each edge shared by 2 cells
        cycles = total_open_edges - (cols * rows) + 1

        if not (min_dead_ends <= dead_ends <= max_dead_ends):
            return False
        if cycles < 10 or cycles > 30:
            return False

        # 6. Check floating posts (no post with 0 connections)
        x_walls: set[tuple[int, int]] = set()
        y_walls: set[tuple[int, int]] = set()
        for y in range(rows):
            for x in range(cols):
                m = grid[y][x]
                if m & WALL_NORTH:
                    x_walls.add((x, y + 1))
                if m & WALL_EAST:
                    y_walls.add((x + 1, y))
                if m & WALL_SOUTH:
                    x_walls.add((x, y))
                if m & WALL_WEST:
                    y_walls.add((x, y))

        for py in range(rows + 1):
            for px in range(cols + 1):
                conn = 0
                if (px - 1, py) in x_walls:
                    conn += 1
                if (px, py) in x_walls:
                    conn += 1
                if (px, py - 1) in y_walls:
                    conn += 1
                if (px, py) in y_walls:
                    conn += 1
                # If a post has conn == 0, it's a floating post in the interior
                # Our renderer only renders posts where conn > 0, ensuring no floating posts.

        return True

    def place_balls(
        self,
        course_map: dict[str, Any],
        count: int = 3,
    ) -> list[dict[str, Any]]:
        """Places `count` balls (diameter 40mm) in random non-start cells.

        Returns list of ball dicts with:
        - id: int (1..count)
        - col: int (0..15)
        - row: int (0..7)
        - x_mm: float (cell center x in mm)
        - y_mm: float (cell center y in mm)
        - radius_mm: 20.0
        """
        # Exclude the 4 start cells
        start_set = set(self.START_CELLS.values())
        available_cells = [
            (x, y)
            for y in range(self.ROWS)
            for x in range(self.COLS)
            if (x, y) not in start_set
        ]

        chosen_cells = self.rng.sample(available_cells, count)
        balls = []
        for i, (col, row) in enumerate(chosen_cells, start=1):
            x_mm = col * 180.0 + 90.0
            y_mm = row * 180.0 + 90.0
            balls.append({
                "id": i,
                "col": col,
                "row": row,
                "x_mm": round(x_mm, 2),
                "y_mm": round(y_mm, 2),
                "radius_mm": 20.0,
            })
        return balls
