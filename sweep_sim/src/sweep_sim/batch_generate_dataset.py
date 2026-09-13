"""Batch dataset generator using Genesis for sweep_eye overhead vision testing.

Generates 30 constrained maze patterns with 3 randomly placed yellow balls (phi 40mm).
Renders each pattern at maximum camera resolution (3280 x 2464, Arducam 8MP IMX219)
from the calibrated overhead position (SW(0,0) above, H=950mm, pitch 44 deg).
Saves images and ground truth annotations into sweep_sim/dataset/sweep_eye/.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
from pathlib import Path
import sys
import time

# Preload cu13 nvrtc shared libraries for PyTorch CUDA 13.0 JIT compatibility
_cu13_lib = Path(sys.prefix) / "lib" / f"python{sys.version_info.major}.{sys.version_info.minor}" / "site-packages" / "nvidia" / "cu13" / "lib"
if _cu13_lib.exists():
    for _so in sorted(_cu13_lib.glob("*.so*")):
        try:
            ctypes.CDLL(str(_so), mode=ctypes.RTLD_GLOBAL)
        except Exception:
            pass

import genesis as gs
import numpy as np
from PIL import Image

from sweep_sim.maze_generator import ConstrainedMazeGenerator


def build_scene_procedural(
    scene: gs.Scene,
    course_map: dict,
    balls: list[dict],
) -> None:
    """Procedurally builds the floor, start zones, walls, posts, and balls in Genesis."""
    # 1. Base Floor (2940 mm x 1500 mm x 18 mm)
    scene.add_entity(
        gs.morphs.Box(
            size=(2.940, 1.500, 0.018),
            pos=(1.44, 0.72, -0.009),
            fixed=True,
        ),
        surface=gs.surfaces.Default(color=(0.18, 0.18, 0.20)),
    )

    # 2. Four Corner Start Plates (180 mm x 180 mm x 1 mm)
    start_positions = [
        (0.09, 0.09),  # SW (cell 0,0)
        (2.79, 0.09),  # SE (cell 15,0)
        (0.09, 1.35),  # NW (cell 0,7)
        (2.79, 1.35),  # NE (cell 15,7)
    ]
    for sx, sy in start_positions:
        scene.add_entity(
            gs.morphs.Box(
                size=(0.18, 0.18, 0.001),
                pos=(sx, sy, 0.0005),
                fixed=True,
            ),
            surface=gs.surfaces.Default(color=(0.85, 0.75, 0.25)),
        )

    # 3. Extract Walls and Posts from bitmask_grid
    grid = course_map["bitmask_grid"]
    h = len(grid)
    w = len(grid[0]) if h > 0 else 0

    x_walls: set[tuple[int, int]] = set()
    y_walls: set[tuple[int, int]] = set()

    for y in range(h):
        for x in range(w):
            m = grid[y][x]
            if m & 1:  # NORTH
                x_walls.add((x, y + 1))
            if m & 2:  # EAST
                y_walls.add((x + 1, y))
            if m & 4:  # SOUTH
                x_walls.add((x, y))
            if m & 8:  # WEST
                y_walls.add((x, y))

    # X-direction walls (Length 168 mm, Thickness 12 mm, Height 50 mm)
    for gx, gy in x_walls:
        cx = gx * 0.18 + 0.09
        cy = gy * 0.18
        # White lower panel (45 mm)
        scene.add_entity(
            gs.morphs.Box(
                size=(0.168, 0.012, 0.045),
                pos=(cx, cy, 0.0225),
                fixed=True,
            ),
            surface=gs.surfaces.Default(color=(0.95, 0.95, 0.95)),
        )
        # Red upper top (5 mm)
        scene.add_entity(
            gs.morphs.Box(
                size=(0.168, 0.012, 0.005),
                pos=(cx, cy, 0.0475),
                fixed=True,
            ),
            surface=gs.surfaces.Default(color=(0.90, 0.15, 0.15)),
        )

    # Y-direction walls (Thickness 12 mm, Length 168 mm, Height 50 mm)
    for gx, gy in y_walls:
        cx = gx * 0.18
        cy = gy * 0.18 + 0.09
        # White lower panel (45 mm)
        scene.add_entity(
            gs.morphs.Box(
                size=(0.012, 0.168, 0.045),
                pos=(cx, cy, 0.0225),
                fixed=True,
            ),
            surface=gs.surfaces.Default(color=(0.95, 0.95, 0.95)),
        )
        # Red upper top (5 mm)
        scene.add_entity(
            gs.morphs.Box(
                size=(0.012, 0.168, 0.005),
                pos=(cx, cy, 0.0475),
                fixed=True,
            ),
            surface=gs.surfaces.Default(color=(0.90, 0.15, 0.15)),
        )

    # Posts (12 mm x 12 mm x 50 mm) - only where at least one wall connects (no floating posts)
    for gy in range(h + 1):
        for gx in range(w + 1):
            conn = 0
            if (gx - 1, gy) in x_walls:
                conn += 1
            if (gx, gy) in x_walls:
                conn += 1
            if (gx, gy - 1) in y_walls:
                conn += 1
            if (gx, gy) in y_walls:
                conn += 1

            if conn > 0:
                px = gx * 0.18
                py = gy * 0.18
                # White lower post (45 mm)
                scene.add_entity(
                    gs.morphs.Box(
                        size=(0.012, 0.012, 0.045),
                        pos=(px, py, 0.0225),
                        fixed=True,
                    ),
                    surface=gs.surfaces.Default(color=(0.95, 0.95, 0.95)),
                )
                # Red post cap (5 mm)
                scene.add_entity(
                    gs.morphs.Box(
                        size=(0.012, 0.012, 0.005),
                        pos=(px, py, 0.0475),
                        fixed=True,
                    ),
                    surface=gs.surfaces.Default(color=(0.90, 0.15, 0.15)),
                )

    # 4. Yellow Balls (phi 40 mm, radius 20 mm = 0.02 m, bright yellow)
    for ball in balls:
        bx = ball["x_mm"] / 1000.0
        by = ball["y_mm"] / 1000.0
        scene.add_entity(
            gs.morphs.Sphere(
                radius=0.02,
                pos=(bx, by, 0.02),
                fixed=True,
            ),
            surface=gs.surfaces.Default(color=(1.0, 0.85, 0.0)),
        )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Batch generate 30 constrained maze patterns and render at 3280x2464."
    )
    parser.add_argument(
        "--num-patterns",
        type=int,
        default=30,
        help="Number of patterns to generate (default: 30)",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="dataset/sweep_eye",
        help="Output directory relative to sweep_sim or absolute (default: dataset/sweep_eye)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Base random seed (default: 42)",
    )
    args = parser.parse_args()

    # Resolve output directory (ensure /home/.../sweep_sim/dataset/sweep_eye)
    out_dir = Path(args.output_dir)
    if not out_dir.is_absolute():
        sweep_sim_dir = Path(__file__).resolve().parents[2]
        out_dir = (sweep_sim_dir / args.output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"=== Generating {args.num_patterns} Constrained Mazes for sweep_eye ===")
    print(f"Output directory: {out_dir}")
    print("Camera Resolution: 3280 x 2464 (8MP IMX219 native)")

    # 1. Initialize Genesis
    try:
        gs.init(backend=gs.gpu)
    except Exception as e:
        print(f"Warning: GPU init failed ({e}), falling back to CPU.")
        gs.init(backend=gs.cpu)

    # Camera parameters (SW(0,0) above, H=950mm, lookat (1.05, 0.53, 0), vertical FOV 93.4 deg)
    cam_pos = (0.09, 0.09, 0.95)
    cam_lookat = (1.05, 0.53, 0.0)
    cam_res = (3280, 2464)
    cam_fov = 93.4

    maze_gen = ConstrainedMazeGenerator(seed=args.seed)
    manifest = {
        "dataset_name": "sweep_eye_30_mazes_max_res",
        "description": "30 constrained RoboSweep mazes with 3 randomly placed yellow balls",
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "resolution": {"width": 3280, "height": 2464},
        "camera_setup": {
            "pos": cam_pos,
            "lookat": cam_lookat,
            "fov": cam_fov,
            "sensor": "Sony IMX219 (Arducam 8MP 175 deg)",
        },
        "patterns": [],
    }

    start_time = time.time()

    for idx in range(1, args.num_patterns + 1):
        pattern_id = f"maze_{idx:03d}"
        print(f"[{idx:02d}/{args.num_patterns:02d}] Generating {pattern_id}...")

        # 1. Generate constrained maze & place 3 balls
        course_map = maze_gen.generate()
        balls = maze_gen.place_balls(course_map, count=3)

        # 2. Build Genesis Scene
        viewer_options = gs.options.ViewerOptions(
            res=cam_res,
            camera_pos=cam_pos,
            camera_lookat=cam_lookat,
            camera_fov=cam_fov,
        )
        scene = gs.Scene(
            show_viewer=False,
            viewer_options=viewer_options,
            rigid_options=gs.options.RigidOptions(dt=0.01),
        )

        build_scene_procedural(scene, course_map, balls)

        cam = scene.add_camera(
            res=cam_res,
            pos=cam_pos,
            lookat=cam_lookat,
            fov=cam_fov,
            GUI=False,
        )

        scene.build()

        # 3. Render frame
        frame_rgb, _, _, _ = cam.render(rgb=True, depth=False)

        # Convert numpy array to PIL Image and save
        if isinstance(frame_rgb, np.ndarray):
            img_data = frame_rgb
        else:
            img_data = frame_rgb.cpu().numpy()

        if img_data.dtype != np.uint8:
            img_data = (np.clip(img_data, 0.0, 1.0) * 255).astype(np.uint8)

        img_path = out_dir / f"{pattern_id}.png"
        Image.fromarray(img_data).save(img_path)

        # 4. Save Ground Truth JSON
        gt_data = {
            "pattern_id": pattern_id,
            "index": idx,
            "course_map": course_map,
            "balls": balls,
            "image_filename": f"{pattern_id}.png",
            "resolution": {"width": 3280, "height": 2464},
        }
        gt_path = out_dir / f"{pattern_id}_gt.json"
        with open(gt_path, "w", encoding="utf-8") as f:
            json.dump(gt_data, f, indent=2)

        manifest["patterns"].append({
            "pattern_id": pattern_id,
            "image_path": str(img_path.name),
            "gt_path": str(gt_path.name),
            "balls_count": len(balls),
            "balls": balls,
        })

    # Save manifest
    manifest_path = out_dir / "manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    elapsed = time.time() - start_time
    print(f"\nSuccessfully generated {args.num_patterns} patterns in {elapsed:.2f}s!")
    print(f"Dataset manifest: {manifest_path}")


if __name__ == "__main__":
    main()
