"""Maze wall and bitmask grid detection module for sweep_eye."""

from __future__ import annotations

from typing import Any
import cv2
import numpy as np

# Wall bitmask constants
WALL_NORTH = 1
WALL_EAST = 2
WALL_SOUTH = 4
WALL_WEST = 8


class MazeDetector:
    """Detects maze walls and extracts 16x8 bitmask_grid from top-down wall-plane image."""

    COLS = 16
    ROWS = 8
    CELL_SIZE_MM = 180.0

    def __init__(
        self,
        topdown_size: tuple[int, int] = (2880, 1440),
        red_threshold: float = 0.025,
    ):
        self.width, self.height = topdown_size
        self.scale_x = self.width / (self.COLS * self.CELL_SIZE_MM)
        self.scale_y = self.height / (self.ROWS * self.CELL_SIZE_MM)
        self.cell_px_x = self.CELL_SIZE_MM * self.scale_x  # 180.0 px
        self.cell_px_y = self.CELL_SIZE_MM * self.scale_y  # 180.0 px
        self.red_threshold = red_threshold

    def create_red_mask(self, topdown_img: np.ndarray) -> np.ndarray:
        """Extracts red pixels corresponding to wall top-caps."""
        hsv = cv2.cvtColor(topdown_img, cv2.COLOR_BGR2HSV)
        mask1 = cv2.inRange(hsv, np.array([0, 70, 70]), np.array([12, 255, 255]))
        mask2 = cv2.inRange(hsv, np.array([165, 70, 70]), np.array([180, 255, 255]))
        return cv2.bitwise_or(mask1, mask2)

    def detect(
        self, topdown_wall_img: np.ndarray
    ) -> tuple[np.ndarray, dict[str, Any]]:
        """Detects walls and returns (bitmask_grid, debug_info).

        Args:
            topdown_wall_img: Top-down image warped onto Z=0.05m wall plane.

        Returns:
            bitmask_grid: np.ndarray of shape (8, 16), uint8 bitmasks
            debug_info: dict with detected X-walls, Y-walls, red_mask, overlay_img
        """
        red_mask = self.create_red_mask(topdown_wall_img)
        overlay = topdown_wall_img.copy()

        # Horizontal walls (X-direction): gy in 0..8, gx in 0..15
        # gy=0 is South (y=0, v=height), gy=8 is North (y=1440, v=0)
        x_walls: dict[tuple[int, int], bool] = {}
        for gy in range(self.ROWS + 1):
            v_center = int(round(self.height - (gy * self.cell_px_y)))
            v_min = max(0, v_center - 14)
            v_max = min(self.height, v_center + 14)

            for gx in range(self.COLS):
                if gy == 0 or gy == self.ROWS:
                    # Boundary walls are always closed by specification
                    is_wall = True
                else:
                    u1 = int(round(gx * self.cell_px_x + 20))
                    u2 = int(round((gx + 1) * self.cell_px_x - 20))
                    roi = red_mask[v_min:v_max, u1:u2]
                    is_wall = np.count_nonzero(roi) > 50

                x_walls[(gx, gy)] = is_wall

                # Draw debug lines
                color = (0, 255, 0) if is_wall else (255, 0, 0)
                thickness = 3 if is_wall else 1
                cv2.line(
                    overlay,
                    (int(gx * self.cell_px_x + 10), v_center),
                    (int((gx + 1) * self.cell_px_x - 10), v_center),
                    color,
                    thickness,
                )

        # Vertical walls (Y-direction): gx in 0..16, gy in 0..7
        # gx=0 is West (u=0), gx=16 is East (u=width)
        y_walls: dict[tuple[int, int], bool] = {}
        for gx in range(self.COLS + 1):
            u_center = int(round(gx * self.cell_px_x))
            u_min = max(0, u_center - 14)
            u_max = min(self.width, u_center + 14)

            for gy in range(self.ROWS):
                if gx == 0 or gx == self.COLS:
                    # Boundary walls are always closed by specification
                    is_wall = True
                else:
                    v1 = int(round(self.height - (gy + 1) * self.cell_px_y + 20))
                    v2 = int(round(self.height - gy * self.cell_px_y - 20))
                    roi = red_mask[v1:v2, u_min:u_max]
                    is_wall = np.count_nonzero(roi) > 50

                y_walls[(gx, gy)] = is_wall

                # Draw debug lines
                color = (0, 255, 0) if is_wall else (255, 0, 0)
                thickness = 3 if is_wall else 1
                cv2.line(
                    overlay,
                    (u_center, int(self.height - gy * self.cell_px_y - 10)),
                    (u_center, int(self.height - (gy + 1) * self.cell_px_y + 10)),
                    color,
                    thickness,
                )

        # Construct 16x8 bitmask grid
        bitmask_grid = np.zeros((self.ROWS, self.COLS), dtype=np.uint8)
        for row in range(self.ROWS):
            for col in range(self.COLS):
                mask = 0
                if x_walls.get((col, row + 1), False):  # North
                    mask |= WALL_NORTH
                if y_walls.get((col + 1, row), False):  # East
                    mask |= WALL_EAST
                if x_walls.get((col, row), False):      # South
                    mask |= WALL_SOUTH
                if y_walls.get((col, row), False):      # West
                    mask |= WALL_WEST
                bitmask_grid[row, col] = mask

        debug_info = {
            "x_walls": x_walls,
            "y_walls": y_walls,
            "red_mask": red_mask,
            "overlay_img": overlay,
        }
        return bitmask_grid, debug_info
