"""Plane-aware homography and perspective transform module for sweep_eye.

Compensates for parallax by computing height-specific homographies:
- H_wall: Calibrated for wall top-caps at Z = 0.05m
- H_ball: Calibrated for yellow ball centers at Z = 0.02m
"""

from __future__ import annotations

import cv2
import numpy as np


class HomographyTransformer:
    """Transforms raw camera image into top-down orthogonal views for walls and balls."""

    COURSE_WIDTH_MM = 2880.0
    COURSE_HEIGHT_MM = 1440.0

    # Calibrated source points on Z = 0.05m plane (wall top-caps)
    # [SW(0, 0), SE(2880, 0), NE(2880, 1440), NW(0, 1440)]
    WALL_TOP_SRC = np.array(
        [
            [1740.3, 2926.1],  # Wall_SW (0, 0, 0.05)
            [2227.3,  759.0],  # Wall_SE (2880, 0, 0.05)
            [1614.1,  671.3],  # Wall_NE (2880, 1440, 0.05)
            [ 109.3, 1652.7],  # Wall_NW (0, 1440, 0.05)
        ],
        dtype=np.float32,
    )

    # Calibrated source points on Z = 0.02m plane (ball centers)
    # [SW(0, 0), SE(2880, 0), NE(2880, 1440), NW(0, 1440)]
    BALL_PLANE_SRC = np.array(
        [
            [1736.6, 2911.3],  # Ball_SW (0, 0, 0.02)
            [2222.6,  773.2],  # Ball_SE (2880, 0, 0.02)
            [1614.3,  683.9],  # Ball_NE (2880, 1440, 0.02)
            [ 140.3, 1670.3],  # Ball_NW (0, 1440, 0.02)
        ],
        dtype=np.float32,
    )

    def __init__(
        self,
        output_size: tuple[int, int] = (2880, 1440),
        wall_src_points: np.ndarray | None = None,
        ball_src_points: np.ndarray | None = None,
    ):
        self.output_width, self.output_height = output_size
        self.scale_x = self.output_width / self.COURSE_WIDTH_MM
        self.scale_y = self.output_height / self.COURSE_HEIGHT_MM

        # Wall destination points (full 2880 x 1440 rectangle)
        # v=1440 is South (Y=0), v=0 is North (Y=1440)
        wall_dst = np.array(
            [
                [0.0, float(self.output_height)],  # SW (0, 0)
                [float(self.output_width), float(self.output_height)],  # SE (2880, 0)
                [float(self.output_width), 0.0],  # NE (2880, 1440)
                [0.0, 0.0],  # NW (0, 1440)
            ],
            dtype=np.float32,
        )

        # Ball destination points (outer maze corners on Z=0.02m plane)
        ball_dst = wall_dst.copy()

        src_wall = wall_src_points if wall_src_points is not None else self.WALL_TOP_SRC
        src_ball = ball_src_points if ball_src_points is not None else self.BALL_PLANE_SRC

        self.H_wall = cv2.getPerspectiveTransform(src_wall, wall_dst)
        self.H_ball = cv2.getPerspectiveTransform(src_ball, ball_dst)

    def warp_walls(self, frame: np.ndarray) -> np.ndarray:
        """Warps frame onto Z=0.05m plane for parallax-free wall top detection."""
        return cv2.warpPerspective(
            frame, self.H_wall, (self.output_width, self.output_height)
        )

    def warp_balls(self, frame: np.ndarray) -> np.ndarray:
        """Warps frame onto Z=0.02m plane for parallax-free ball centroid detection."""
        return cv2.warpPerspective(
            frame, self.H_ball, (self.output_width, self.output_height)
        )

    def pixel_to_course_mm(self, px_x: float, px_y: float) -> tuple[float, float]:
        """Converts pixel coordinate in top-down image to course mm."""
        x_mm = px_x / self.scale_x
        y_mm = (self.output_height - px_y) / self.scale_y
        return (x_mm, y_mm)

    def course_mm_to_pixel(self, x_mm: float, y_mm: float) -> tuple[float, float]:
        """Converts course mm to pixel coordinate in top-down image."""
        px_x = x_mm * self.scale_x
        px_y = self.output_height - (y_mm * self.scale_y)
        return (px_x, px_y)
