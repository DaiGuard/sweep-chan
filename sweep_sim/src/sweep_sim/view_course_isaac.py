"""Launches Isaac Sim GUI to view course.usd with appropriate lighting and camera."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys
import time

parser = argparse.ArgumentParser(description="View course in Isaac Sim with Arducam 175° camera.")
parser.add_argument(
    "--camera",
    choices=["sweepeye", "persp"],
    default="sweepeye",
    help="Camera view: 'sweepeye' (Arducam 8MP IMX219 175° overhead) or 'persp' (oblique view). Default: sweepeye",
)
parser.add_argument("--headless", action="store_true", help="Run in headless mode")


def main() -> None:
    """Main function to launch Isaac Sim viewer with course and cameras."""
    args, _ = parser.parse_known_args()

    from isaacsim import SimulationApp

    # GUI モードで SimulationApp を起動 (DISPLAY 環境変数を使用)
    config = {
        "headless": args.headless,
        "renderer": "RayTracedLighting",
        "width": 1280,
        "height": 720,
    }
    simulation_app = SimulationApp(config)

    try:
        import carb
        from isaacsim.core.api import World
        from isaacsim.core.utils.viewports import set_camera_view
        import numpy as np
        import omni.kit.viewport.utility
        import omni.usd
        from pxr import Gf, UsdGeom, UsdLux

        # 1. World とステージの準備
        world = World(physics_dt=0.01, rendering_dt=0.02)
        stage = omni.usd.get_context().get_stage()

        # 2. モデルパス解決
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
        usd_path = str(course_usd_path)

        print(f"Loading course USD: {usd_path}")

        # 3. コースを /World/Course にリファレンス追加
        course_prim = stage.DefinePrim("/World/Course", "Xform")
        course_prim.GetReferences().AddReference(usd_path)

        # 4. ライティングの追加 (DomeLight で全体を明るく自然に照射)
        dome_light = UsdLux.DomeLight.Define(stage, "/World/DomeLight")
        dome_light.CreateIntensityAttr(1500.0)
        dome_light.CreateExposureAttr(0.0)

        # 上空からのディスタントライト（太陽光、陰影のアクセント）
        sun_light = UsdLux.DistantLight.Define(stage, "/World/SunLight")
        sun_light.CreateIntensityAttr(2000.0)
        sun_xform = UsdGeom.Xformable(sun_light)
        sun_xform.AddRotateXYZOp().Set(Gf.Vec3f(-55.0, 30.0, 0.0))

        # 5. Arducam 8MP IMX219 175° 俯瞰カメラの追加 (/World/SweepEyeCamera)
        camera_usd_path = models_dir / "sweep_eye" / "sweep_eye_camera.usda"
        if not camera_usd_path.exists():
            camera_usd_path = models_dir / "sweep_eye" / "sweep_eye.usd"

        sweep_eye_prim = stage.DefinePrim("/World/SweepEyeCamera", "Xform")
        if camera_usd_path.exists():
            sweep_eye_prim.GetReferences().AddReference(str(camera_usd_path))
            print(f"Loaded SweepEyeCamera USD reference: {camera_usd_path}")
        else:
            # フォールバック: 直接ステージ上に定義
            sweep_eye_xform = UsdGeom.Xformable(sweep_eye_prim)
            sweep_eye_xform.AddTranslateOp().Set(Gf.Vec3d(0.09, 0.09, 0.95))
            sweep_eye_xform.AddRotateXYZOp().Set(Gf.Vec3f(44.0, 0.0, -64.983))
            cam = UsdGeom.Camera.Define(stage, "/World/SweepEyeCamera/Camera")
            cam.CreateFocalLengthAttr(1.3)
            cam.CreateHorizontalApertureAttr(3.68)
            cam.CreateVerticalApertureAttr(2.76)
            cam.CreateClippingRangeAttr(Gf.Vec2f(0.01, 10.0))
            print("Created SweepEyeCamera programmatically on stage.")

        # 6. カメラ視点の設定
        sweepeye_cam_path = "/World/SweepEyeCamera/Camera"
        if args.camera == "sweepeye":
            print(f"Target camera view: Arducam 175° overhead ({sweepeye_cam_path})")
        else:
            # 斜め俯瞰ビュー (南側やや上空から見下ろす)
            set_camera_view(
                eye=np.array([1.44, -1.8, 3.2]),
                target=np.array([1.44, 0.72, 0.0]),
                camera_prim_path="/OmniverseKit_Persp",
            )
            print("Target camera view: Perspective oblique (/OmniverseKit_Persp)")

        world.reset()
        print("Isaac Sim initialized successfully. Rendering course in GUI...")

        screenshot_taken = False
        screenshot_name = f"isaac_sim_{args.camera}_screenshot.png"
        screenshot_path = str(models_dir / screenshot_name)

        frame_count = 0
        while simulation_app.is_running():
            # ビューポートのアクティブカメラを希望のカメラに設定
            if frame_count == 2:
                try:
                    viewport_api = omni.kit.viewport.utility.get_active_viewport()
                    if viewport_api:
                        target_path = (
                            sweepeye_cam_path if args.camera == "sweepeye" else "/OmniverseKit_Persp"
                        )
                        viewport_api.camera_path = target_path
                        print(f"Viewport active camera switched to: {target_path}")
                except Exception as e:
                    print(f"Notice setting viewport camera: {e}")

            world.step(render=True)
            frame_count += 1

            # 30フレーム経過後にスクリーンショットを自動保存
            if frame_count == 30 and not screenshot_taken:
                try:
                    viewport_api = omni.kit.viewport.utility.get_active_viewport()
                    if viewport_api:
                        omni.kit.viewport.utility.capture_viewport_to_file(
                            viewport_api, screenshot_path
                        )
                        print(f"Viewport screenshot captured: {screenshot_path}")
                        screenshot_taken = True
                except Exception as e:
                    print(f"Screenshot capture notice: {e}")

            time.sleep(0.01)

    except Exception as e:
        print(f"Error in Isaac Sim execution: {e}")
        import traceback
        traceback.print_exc()

    finally:
        print("Closing Isaac Sim SimulationApp...")
        simulation_app.close()
        print("Isaac Sim closed.")


if __name__ == "__main__":
    main()


