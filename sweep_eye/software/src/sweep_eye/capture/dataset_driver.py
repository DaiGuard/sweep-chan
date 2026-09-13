"""Virtual camera driver reading from generated simulation dataset."""

from __future__ import annotations

import json
from pathlib import Path
import cv2
import numpy as np

from sweep_eye.capture.base import BaseCameraDriver


class DatasetCameraDriver(BaseCameraDriver):
    """Feeds frames from sweep_sim/dataset/sweep_eye/ for offline testing."""

    def __init__(self, dataset_dir: Path | str):
        self.dataset_dir = Path(dataset_dir)
        if not self.dataset_dir.exists():
            raise FileNotFoundError(f"Dataset directory not found: {self.dataset_dir}")

        manifest_file = self.dataset_dir / "manifest.json"
        if manifest_file.exists():
            with open(manifest_file, "r", encoding="utf-8") as f:
                self.manifest = json.load(f)
            self.pattern_ids = [p["pattern_id"] for p in self.manifest.get("patterns", [])]
        else:
            # Fallback to scanning *.png
            pngs = sorted(self.dataset_dir.glob("maze_*.png"))
            self.pattern_ids = [p.stem for p in pngs]
            self.manifest = None

        if not self.pattern_ids:
            raise ValueError(f"No maze patterns found in {self.dataset_dir}")

        self.current_idx = 0
        self._current_frame: np.ndarray | None = None
        self._res = (3280, 2464)

    def __len__(self) -> int:
        return len(self.pattern_ids)

    def set_pattern(self, pattern_id: str) -> None:
        """Selects specific pattern by ID (e.g. 'maze_001')."""
        if pattern_id not in self.pattern_ids:
            raise KeyError(f"Pattern {pattern_id} not found in dataset.")
        self.current_idx = self.pattern_ids.index(pattern_id)
        self._load_frame()

    def set_index(self, idx: int) -> None:
        """Sets current index (0..len-1)."""
        if not (0 <= idx < len(self.pattern_ids)):
            raise IndexError(f"Index {idx} out of range (0..{len(self.pattern_ids)-1}).")
        self.current_idx = idx
        self._load_frame()

    def get_current_pattern_id(self) -> str:
        return self.pattern_ids[self.current_idx]

    def get_ground_truth(self) -> dict:
        """Loads and returns the corresponding Ground Truth JSON for current pattern."""
        pid = self.get_current_pattern_id()
        gt_path = self.dataset_dir / f"{pid}_gt.json"
        if not gt_path.exists():
            raise FileNotFoundError(f"Ground truth JSON not found: {gt_path}")
        with open(gt_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _load_frame(self) -> None:
        pid = self.get_current_pattern_id()
        img_path = self.dataset_dir / f"{pid}.png"
        if not img_path.exists():
            raise FileNotFoundError(f"Image not found: {img_path}")
        frame = cv2.imread(str(img_path))
        if frame is None:
            raise IOError(f"Failed to read image {img_path}")
        self._current_frame = frame
        self._res = (frame.shape[1], frame.shape[0])

    def read(self) -> tuple[bool, np.ndarray | None]:
        if self._current_frame is None:
            self._load_frame()
        frame = self._current_frame.copy() if self._current_frame is not None else None
        return (frame is not None, frame)

    def next_frame(self) -> tuple[bool, np.ndarray | None]:
        """Advances to next pattern and returns frame."""
        self.current_idx = (self.current_idx + 1) % len(self.pattern_ids)
        self._load_frame()
        return self.read()

    def release(self) -> None:
        self._current_frame = None

    def get_resolution(self) -> tuple[int, int]:
        return self._res
