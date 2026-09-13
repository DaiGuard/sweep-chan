"""Integrated vision pipeline for sweep_eye."""

from __future__ import annotations

from typing import Any
import cv2
import numpy as np

from sweep_eye.vision.undistort import LensUndistorter
from sweep_eye.vision.homography import HomographyTransformer
from sweep_eye.vision.maze_detector import MazeDetector
from sweep_eye.vision.ball_detector import BallDetector


class VisionPipeline:
    """Orchestrates undistortion, homography warping, maze and ball detection."""

    def __init__(
        self,
        topdown_size: tuple[int, int] = (2880, 1440),
        wall_src_points: np.ndarray | None = None,
        ball_src_points: np.ndarray | None = None,
    ):
        self.undistorter = LensUndistorter()
        self.transformer = HomographyTransformer(
            output_size=topdown_size,
            wall_src_points=wall_src_points,
            ball_src_points=ball_src_points,
        )
        self.maze_detector = MazeDetector(topdown_size=topdown_size)
        self.ball_detector = BallDetector(topdown_size=topdown_size)

    def process(
        self, raw_frame: np.ndarray
    ) -> dict[str, Any]:
        """Runs the complete vision processing pipeline.

        Args:
            raw_frame: Raw camera frame (BGR)

        Returns:
            dict containing:
                - topdown_img: np.ndarray (2880x1440 BGR wall-plane view)
                - topdown_ball_img: np.ndarray (2880x1440 BGR ball-plane view)
                - bitmask_grid: np.ndarray (8, 16) uint8
                - balls: list[dict]
                - overlay_img: np.ndarray with walls and balls drawn
                - maze_debug: dict
                - ball_debug: dict
        """
        # 1. Undistort
        undistorted = self.undistorter.undistort(raw_frame)

        # 2. Homography Warp (dual-plane: Z=0.05m for walls, Z=0.02m for balls)
        topdown_wall = self.transformer.warp_walls(undistorted)
        topdown_ball = self.transformer.warp_balls(undistorted)

        # 3. Detect Maze Walls
        bitmask_grid, maze_debug = self.maze_detector.detect(topdown_wall)

        # 4. Detect Balls
        balls, ball_debug = self.ball_detector.detect(topdown_ball)

        # 5. Composite Overlay
        composite_overlay = maze_debug["overlay_img"].copy()
        # Draw balls on top of wall overlay
        for b in balls:
            px_x, px_y = self.transformer.course_mm_to_pixel(b["x_mm"], b["y_mm"])
            cv2.circle(composite_overlay, (int(round(px_x)), int(round(px_y))), 20, (0, 255, 255), 3)
            cv2.drawMarker(
                composite_overlay,
                (int(round(px_x)), int(round(px_y))),
                (0, 0, 255),
                cv2.MARKER_CROSS,
                15,
                2,
            )
            cv2.putText(
                composite_overlay,
                f"Ball {b['id']} ({b['x_mm']:.0f},{b['y_mm']:.0f})",
                (int(round(px_x)) + 15, int(round(px_y)) - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 255),
                2,
            )

        return {
            "topdown_img": topdown_wall,
            "topdown_ball_img": topdown_ball,
            "bitmask_grid": bitmask_grid,
            "balls": balls,
            "overlay_img": composite_overlay,
            "maze_debug": maze_debug,
            "ball_debug": ball_debug,
        }
