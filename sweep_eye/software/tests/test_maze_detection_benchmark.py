"""Benchmark test suite evaluating maze and ball detection on the 30-pattern dataset."""

from __future__ import annotations

import json
from pathlib import Path
import cv2
import numpy as np
import pytest

from sweep_eye.capture.dataset_driver import DatasetCameraDriver
from sweep_eye.vision.pipeline import VisionPipeline


def find_dataset_dir() -> Path:
    candidates = [
        Path("/home/dai_guard/Workspaces/sweep-chan/sweep_sim/dataset/sweep_eye"),
        Path(__file__).resolve().parents[3] / "sweep_sim" / "dataset" / "sweep_eye",
    ]
    for c in candidates:
        if c.exists() and (c / "manifest.json").exists():
            return c
    # If manifest doesn't exist yet, check directory
    for c in candidates:
        if c.exists():
            return c
    pytest.skip("Dataset directory sweep_sim/dataset/sweep_eye/ not found.")


class TestMazeDetectionBenchmark:
    """Benchmark test evaluating accuracy across 30 constrained maze patterns."""

    @pytest.fixture(scope="class")
    def dataset_driver(self):
        dataset_dir = find_dataset_dir()
        return DatasetCameraDriver(dataset_dir)

    @pytest.fixture(scope="class")
    def pipeline(self):
        return VisionPipeline(topdown_size=(2880, 1440))

    def test_benchmark_all_patterns(self, dataset_driver: DatasetCameraDriver, pipeline: VisionPipeline):
        num_patterns = len(dataset_driver)
        assert num_patterns > 0, "No patterns available in dataset."

        output_dir = Path("/home/dai_guard/Workspaces/sweep-chan/sweep_eye/test_output")
        output_dir.mkdir(parents=True, exist_ok=True)

        total_cells = 0
        matching_cells = 0

        total_gt_walls = 0
        true_positive_walls = 0
        false_positive_walls = 0
        false_negative_walls = 0

        total_gt_balls = 0
        detected_gt_balls = 0
        ball_position_errors_mm: list[float] = []

        print(f"\n=== Evaluating {num_patterns} Maze Patterns ===")

        for idx in range(num_patterns):
            dataset_driver.set_index(idx)
            pid = dataset_driver.get_current_pattern_id()
            success, raw_frame = dataset_driver.read()
            assert success and raw_frame is not None, f"Failed to read {pid}"

            gt_data = dataset_driver.get_ground_truth()
            gt_grid = np.array(gt_data["course_map"]["bitmask_grid"], dtype=np.uint8)
            gt_balls = gt_data["balls"]

            # Run pipeline
            result = pipeline.process(raw_frame)
            pred_grid = result["bitmask_grid"]
            pred_balls = result["balls"]

            # Save debug overlay for the first 3 patterns and any failure
            if idx < 3:
                overlay_path = output_dir / f"debug_overlay_{pid}.png"
                cv2.imwrite(str(overlay_path), result["overlay_img"])

            # 1. Cell-by-cell bitmask accuracy
            matches = np.sum(gt_grid == pred_grid)
            matching_cells += int(matches)
            total_cells += 128

            # Wall segment accuracy (check individual bits N=1, E=2, S=4, W=8)
            for r in range(8):
                for c in range(16):
                    for bit in [1, 2, 4, 8]:
                        gt_has = bool(gt_grid[r, c] & bit)
                        pred_has = bool(pred_grid[r, c] & bit)

                        if gt_has:
                            total_gt_walls += 1
                            if pred_has:
                                true_positive_walls += 1
                            else:
                                false_negative_walls += 1
                        else:
                            if pred_has:
                                false_positive_walls += 1

            # 2. Ball detection accuracy
            total_gt_balls += len(gt_balls)
            for gb in gt_balls:
                gx, gy = gb["x_mm"], gb["y_mm"]
                # Find closest predicted ball
                best_dist = float("inf")
                best_cell_match = False
                for pb in pred_balls:
                    dist = float(np.hypot(pb["x_mm"] - gx, pb["y_mm"] - gy))
                    if dist < best_dist:
                        best_dist = dist
                        best_cell_match = (pb["col"] == gb["col"] and pb["row"] == gb["row"])

                # If within 40mm (ball diameter) or within same cell (< 50mm), count as matched
                if best_dist <= 40.0 or (best_cell_match and best_dist <= 50.0):
                    detected_gt_balls += 1
                    ball_position_errors_mm.append(best_dist)

        # Compute summary metrics
        cell_accuracy = (matching_cells / total_cells) * 100.0
        wall_precision = (
            (true_positive_walls / (true_positive_walls + false_positive_walls) * 100.0)
            if (true_positive_walls + false_positive_walls) > 0
            else 0.0
        )
        wall_recall = (
            (true_positive_walls / (true_positive_walls + false_negative_walls) * 100.0)
            if (true_positive_walls + false_negative_walls) > 0
            else 0.0
        )
        ball_recall = (detected_gt_balls / total_gt_balls) * 100.0 if total_gt_balls > 0 else 0.0
        mean_ball_error = float(np.mean(ball_position_errors_mm)) if ball_position_errors_mm else 0.0

        print(f"\n--- Benchmark Results ({num_patterns} Patterns) ---")
        print(f"Cell Bitmask Exact Match Rate : {cell_accuracy:.2f}% ({matching_cells}/{total_cells})")
        print(f"Wall Segment Precision        : {wall_precision:.2f}%")
        print(f"Wall Segment Recall           : {wall_recall:.2f}%")
        print(f"Ball Detection Rate           : {ball_recall:.2f}% ({detected_gt_balls}/{total_gt_balls})")
        print(f"Mean Ball Position Error      : {mean_ball_error:.2f} mm")

        # Assertions for quality thresholds
        assert cell_accuracy >= 95.0, f"Cell exact match rate too low: {cell_accuracy:.2f}%"
        assert wall_recall >= 97.0, f"Wall recall too low: {wall_recall:.2f}%"
        assert ball_recall >= 95.0, f"Ball recall too low: {ball_recall:.2f}%"
        assert mean_ball_error <= 15.0, f"Mean ball error too high: {mean_ball_error:.2f} mm"
