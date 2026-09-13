"""Abstract base camera driver interface for sweep_eye."""

from __future__ import annotations

from abc import ABC, abstractmethod
import numpy as np


class BaseCameraDriver(ABC):
    """Abstract interface for camera capture drivers."""

    @abstractmethod
    def read(self) -> tuple[bool, np.ndarray | None]:
        """Reads a frame from the camera.

        Returns:
            tuple of (success: bool, frame: np.ndarray | None in BGR format)
        """
        pass

    @abstractmethod
    def release(self) -> None:
        """Releases camera resources."""
        pass

    @abstractmethod
    def get_resolution(self) -> tuple[int, int]:
        """Returns (width, height) in pixels."""
        pass
