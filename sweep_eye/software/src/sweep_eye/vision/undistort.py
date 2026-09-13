"""Lens distortion correction module for sweep_eye."""

from __future__ import annotations

import cv2
import numpy as np


class LensUndistorter:
    """Corrects lens distortion for ultra-wide Arducam 175 deg camera."""

    def __init__(
        self,
        camera_matrix: np.ndarray | None = None,
        dist_coeffs: np.ndarray | None = None,
        is_fisheye: bool = False,
    ):
        self.camera_matrix = camera_matrix
        self.dist_coeffs = dist_coeffs
        self.is_fisheye = is_fisheye

    def undistort(self, frame: np.ndarray) -> np.ndarray:
        """Undistorts frame. If no calibration parameters are set (e.g. simulated pinhole), returns copy."""
        if self.camera_matrix is None or self.dist_coeffs is None:
            return frame.copy()

        h, w = frame.shape[:2]
        if self.is_fisheye:
            new_k = cv2.fisheye.estimateNewCameraMatrixForUndistortRectify(
                self.camera_matrix, self.dist_coeffs, (w, h), np.eye(3), balance=0.0
            )
            return cv2.fisheye.undistortImage(
                frame, self.camera_matrix, self.dist_coeffs, Knew=new_k
            )
        else:
            return cv2.undistort(frame, self.camera_matrix, self.dist_coeffs)
