"""Lightweight course viewer using Genesis (genesis-world).

Provides fast startup (1-3 seconds) for quick course layout verification,
camera angle testing, and basic physics simulation as an alternative to Isaac Sim.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

import genesis as gs
import numpy as np
from PIL import Image


def load_course_map(models_dir: Path) -> dict:
    """Loads course_map.json from models directory."""
    candidates = [
        models_dir / "course" / "course_map.json",
        models_dir / "course_map.json",
    ]
    for p in candidates:
        if p.exists():
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
    raise FileNotFoundError(f"course_map.json not found in {models_dir}")


def load_course_usd(scene: gs.Scene, usd_path: Path) -> None:
    """Loads course.usd as a rigid entity in the Genesis scene."""
    print(f"Loading course USD: {usd_path}")
    scene.add_entity(
        gs.morphs.USD(
            file=str(usd_path),
            fixed=True,
        )
    )


def build_course(scene: gs.Scene, course_map: dict) -> None:
    """Constructs the course field, walls, posts, and start zones procedurally."""
    # 1. ベース床 (Base Floor: 2940 mm x 1500 mm x 18 mm)
    # X: -0.03 ~ 2.91 m (center: 1.44 m)
    # Y: -0.03 ~ 1.47 m (center: 0.72 m)
    # Z: -0.018 ~ 0.0 m (center: -0.009 m)
    scene.add_entity(
        gs.morphs.Box(
            size=(2.940, 1.500, 0.018),
            pos=(1.44, 0.72, -0.009),
            fixed=True,
        ),
        surface=gs.surfaces.Default(color=(0.18, 0.18, 0.20)),
    )

    # 2. 四隅スタートプレート (180mm x 180mm x 1mm)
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

    # 3. 壁と支柱の抽出
    grid = course_map.get("bitmask_grid", [])
    h = len(grid)
    w = len(grid[0]) if h > 0 else 0

    x_walls: set[tuple[int, int]] = set()  # (gx, gy) -> horizontal wall along y = gy * 0.18
    y_walls: set[tuple[int, int]] = set()  # (gx, gy) -> vertical wall along x = gx * 0.18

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

    # X 方向壁 (長さ 168mm, 厚み 12mm, 高さ 50mm)
    for gx, gy in x_walls:
        cx = gx * 0.18 + 0.09
        cy = gy * 0.18
        # 白パネル (下部 45mm)
        scene.add_entity(
            gs.morphs.Box(
                size=(0.168, 0.012, 0.045),
                pos=(cx, cy, 0.0225),
                fixed=True,
            ),
            surface=gs.surfaces.Default(color=(0.95, 0.95, 0.95)),
        )
        # 赤色上端トップ (上部 5mm)
        scene.add_entity(
            gs.morphs.Box(
                size=(0.168, 0.012, 0.005),
                pos=(cx, cy, 0.0475),
                fixed=True,
            ),
            surface=gs.surfaces.Default(color=(0.90, 0.15, 0.15)),
        )

    # Y 方向壁 (厚み 12mm, 長さ 168mm, 高さ 50mm)
    for gx, gy in y_walls:
        cx = gx * 0.18
        cy = gy * 0.18 + 0.09
        # 白パネル
        scene.add_entity(
            gs.morphs.Box(
                size=(0.012, 0.168, 0.045),
                pos=(cx, cy, 0.0225),
                fixed=True,
            ),
            surface=gs.surfaces.Default(color=(0.95, 0.95, 0.95)),
        )
        # 赤色上端トップ
        scene.add_entity(
            gs.morphs.Box(
                size=(0.012, 0.168, 0.005),
                pos=(cx, cy, 0.0475),
                fixed=True,
            ),
            surface=gs.surfaces.Default(color=(0.90, 0.15, 0.15)),
        )

    # 4. 支柱 (12mm x 12mm x 50mm) - 接続壁 >= 1 の格子点のみ
    for gy in range(9):
        for gx in range(17):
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
                # 白柱 (下部 45mm)
                scene.add_entity(
                    gs.morphs.Box(
                        size=(0.012, 0.012, 0.045),
                        pos=(px, py, 0.0225),
                        fixed=True,
                    ),
                    surface=gs.surfaces.Default(color=(0.95, 0.95, 0.95)),
                )
                # 赤キャップ (上部 5mm)
                scene.add_entity(
                    gs.morphs.Box(
                        size=(0.012, 0.012, 0.005),
                        pos=(px, py, 0.0475),
                        fixed=True,
                    ),
                    surface=gs.surfaces.Default(color=(0.90, 0.15, 0.15)),
                )


def main() -> None:
    """Main entrypoint for Genesis course viewer."""
    parser = argparse.ArgumentParser(
        description="Lightweight course viewer using Genesis (genesis-world)."
    )
    parser.add_argument(
        "--camera",
        choices=["sweepeye", "persp"],
        default="sweepeye",
        help="Camera view: 'sweepeye' (Arducam 8MP IMX219 175° overhead) or 'persp' (oblique view). Default: sweepeye",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run in headless mode (saves screenshot and exits)",
    )
    parser.add_argument(
        "--cpu",
        action="store_true",
        help="Force CPU backend instead of GPU",
    )
    args = parser.parse_args()

    # 1. Genesis の初期化 (GPU優先, フォールバックCPU)
    backend = gs.cpu if args.cpu else gs.gpu
    try:
        gs.init(backend=backend)
    except Exception as e:
        print(f"Warning: Failed to init with GPU backend ({e}). Falling back to CPU.")
        gs.init(backend=gs.cpu)

    # 2. パス解決
    script_dir = Path(__file__).resolve().parent
    candidates = [
        script_dir.parents[1] / "models",
        script_dir.parents[2] / "models",
        Path("/home/dai_guard/Workspaces/sweep-chan/sweep_sim/models"),
    ]
    models_dir = next((c for c in candidates if c.exists()), candidates[0])

    course_usd_path = models_dir / "course" / "course.usd"
    if not course_usd_path.exists():
        course_usd_path = models_dir / "course.usd"

    # 3. カメラパラメータの設定
    if args.camera == "sweepeye":
        # SW(0,0) 直上 (0.09, 0.09, 0.95) から (1.05, 0.53, 0.0) を見下ろす
        cam_pos = (0.09, 0.09, 0.95)
        cam_lookat = (1.05, 0.53, 0.0)
        # Genesis の camera_fov は垂直 FOV (degrees)。
        # Isaac Sim (アパーチャ 3.68x2.76mm, f=1.3mm, 16:9比率) の実効垂直 FOV (約 77.0°) に統一
        cam_fov = 77.0
    else:
        # 斜め俯瞰
        cam_pos = (1.44, -1.8, 2.5)
        cam_lookat = (1.44, 0.72, 0.0)
        cam_fov = 65.0

    # 4. シーンの作成
    viewer_options = gs.options.ViewerOptions(
        res=(1280, 720),
        camera_pos=cam_pos,
        camera_lookat=cam_lookat,
        camera_fov=cam_fov,
    )
    scene = gs.Scene(
        show_viewer=not args.headless,
        viewer_options=viewer_options,
        rigid_options=gs.options.RigidOptions(dt=0.01),
    )

    # 5. コースのロード (course.usd 優先、フォールバックで course_map.json プロシージャル生成)
    if course_usd_path.exists():
        load_course_usd(scene, course_usd_path)
    else:
        print(
            "course.usd not found. Falling back to procedural generation from course_map.json..."
        )
        course_map = load_course_map(models_dir)
        build_course(scene, course_map)

    # カメラセンサの追加 (レンダリング・撮影用)
    cam = scene.add_camera(
        res=(1280, 720),
        pos=cam_pos,
        lookat=cam_lookat,
        fov=cam_fov,
    )

    # 6. シーンのビルド
    print("Building Genesis scene...")
    scene.build()
    print("Genesis scene built successfully!")

    # 7. 実行 / レンダリング
    screenshot_path = models_dir / f"genesis_{args.camera}_screenshot.png"

    if args.headless:
        print(f"Rendering scene in headless mode ({args.camera} view)...")
        rgb, _, _, _ = cam.render(rgb=True, depth=False, segmentation=False, normal=False)
        img = Image.fromarray(rgb)
        img.save(screenshot_path)
        print(f"Screenshot successfully saved to: {screenshot_path}")
    else:
        print(
            f"Genesis interactive viewer running ({args.camera} view). Close window or press Ctrl+C to exit."
        )
        # プレビュースクリーンショットを保存
        rgb, _, _, _ = cam.render(rgb=True, depth=False, segmentation=False, normal=False)
        img = Image.fromarray(rgb)
        img.save(screenshot_path)
        print(f"Viewport screenshot captured: {screenshot_path}")

        try:
            while True:
                scene.step()
                time.sleep(0.01)
        except KeyboardInterrupt:
            print("Viewer closed.")


if __name__ == "__main__":
    main()
