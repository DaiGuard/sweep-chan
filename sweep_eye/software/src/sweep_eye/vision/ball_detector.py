"""Yellow ball detection module for sweep_eye."""

from __future__ import annotations

import cv2
import numpy as np


class BallDetector:
    """Detects yellow balls (phi 40mm) from top-down orthogonal image."""

    CELL_SIZE_MM = 180.0
    BALL_RADIUS_MM = 20.0

    def __init__(
        self,
        topdown_size: tuple[int, int] = (2880, 1440),
        min_area: float = 100.0,
        max_area: float = 4000.0,
        min_circularity: float = 0.35,
    ):
        self.width, self.height = topdown_size
        self.scale_x = self.width / 2880.0
        self.scale_y = self.height / 1440.0
        self.min_area = min_area * (self.scale_x * self.scale_y)
        self.max_area = max_area * (self.scale_x * self.scale_y)
        self.min_circularity = min_circularity

    def create_yellow_mask(self, topdown_img: np.ndarray) -> np.ndarray:
        """Extracts yellow pixels corresponding to ping-pong balls."""
        hsv = cv2.cvtColor(topdown_img, cv2.COLOR_BGR2HSV)
        # Yellow hue typically spans [18, 38]
        mask = cv2.inRange(
            hsv,
            np.array([18, 90, 90], dtype=np.uint8),
            np.array([38, 255, 255], dtype=np.uint8),
        )
        # Mask out 4 corner start zones with 200mm margin (safely clears 180mm gold plates
        # and optical flare while leaving adjacent balls at >=250mm completely untouched)
        margin_x = int(round(200.0 * self.scale_x))
        margin_y = int(round(200.0 * self.scale_y))
        sw_y = int(self.height - margin_y)
        se_x = int(self.width - margin_x)

        mask[sw_y:, :margin_x] = 0        # SW (cell 0,0)
        mask[sw_y:, se_x:] = 0            # SE (cell 15,0)
        mask[:margin_y, :margin_x] = 0    # NW (cell 0,7)
        mask[:margin_y, se_x:] = 0        # NE (cell 15,7)

        # Morphological opening to remove small noise
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        return mask

    def detect(
        self, topdown_img: np.ndarray
    ) -> tuple[list[dict], dict[str, Any]]:
        """Detects balls and returns (ball_list, debug_info).

        Returns:
            ball_list: list of dicts with:
                - id: int (1..N)
                - x_mm: float
                - y_mm: float
                - col: int (0..15)
                - row: int (0..7)
                - radius_px: float
            debug_info: dict with yellow_mask, overlay_img
        """
        yellow_mask = self.create_yellow_mask(topdown_img)
        overlay = topdown_img.copy()

        contours, _ = cv2.findContours(
            yellow_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        detected_balls = []
        ball_idx = 1

        for cnt in contours:
            area = cv2.contourArea(cnt)
            if not (self.min_area <= area <= self.max_area):
                continue

            perimeter = cv2.arcLength(cnt, True)
            if perimeter < 1e-4:
                continue

            circularity = 4.0 * np.pi * area / (perimeter * perimeter)
            if circularity < self.min_circularity:
                continue

            # Compute centroid
            M = cv2.moments(cnt)
            if M["m00"] == 0:
                continue
            u = M["m10"] / M["m00"]
            v = M["m01"] / M["m00"]

            # Convert to course mm
            x_mm = u / self.scale_x
            y_mm = (self.height - v) / self.scale_y
            col = int(np.clip(x_mm // self.CELL_SIZE_MM, 0, 15))
            row = int(np.clip(y_mm // self.CELL_SIZE_MM, 0, 7))

            # Exclude start cells (balls are never placed in start cells per course rules)
            if (col, row) in [(0, 0), (15, 0), (0, 7), (15, 7)]:
                continue

            detected_balls.append({
                "id": ball_idx,
                "x_mm": round(float(x_mm), 2),
                "y_mm": round(float(y_mm), 2),
                "col": col,
                "row": row,
                "area": float(area),
                "circularity": round(float(circularity), 3),
            })

            # Draw debug circle and marker
            radius_px = int(round(self.BALL_RADIUS_MM * self.scale_x))
            cv2.circle(overlay, (int(round(u)), int(round(v))), radius_px, (0, 255, 255), 3)
            cv2.drawMarker(
                overlay,
                (int(round(u)), int(round(v))),
                (0, 0, 255),
                cv2.MARKER_CROSS,
                15,
                2,
            )
            cv2.putText(
                overlay,
                f"B{ball_idx}: ({x_mm:.0f}, {y_mm:.0f})",
                (int(round(u)) + 15, int(round(v)) - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 255),
                2,
            )
            ball_idx += 1

        # Sort balls by ID or X coordinate for stability
        detected_balls.sort(key=lambda b: (b["x_mm"], b["y_mm"]))
        for i, b in enumerate(detected_balls, start=1):
            b["id"] = i

        debug_info = {
            "yellow_mask": yellow_mask,
            "overlay_img": overlay,
        }
        return detected_balls, debug_info
