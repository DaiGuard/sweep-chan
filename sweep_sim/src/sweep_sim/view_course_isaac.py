"""Launches Isaac Sim GUI to view course.usd with appropriate lighting and camera."""

from __future__ import annotations

import os
from pathlib import Path
import sys
import time

from isaacsim import SimulationApp

# GUI モードで SimulationApp を起動 (DISPLAY 環境変数を使用)
CONFIG = {
    "headless": False,
    "renderer": "RayTracedLighting",
    "width": 1280,
    "height": 720,
}
simulation_app = SimulationApp(CONFIG)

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

    # 2. course.usd のパス解決
    script_dir = Path(__file__).resolve().parent
    models_dir = script_dir.parents[1] / "models"
    usd_path = str(models_dir / "course.usd")

    if not os.path.exists(usd_path):
        usd_path = "/home/dai_guard/Workspaces/sweep-chan/sweep_sim/models/course.usd"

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

    # 5. カメラ視点をコース全体が見下ろせる俯瞰位置に設定
    # コース中心: (1.44, 0.72, 0.0)
    # 視点: (1.44, -1.8, 3.0) -> 南側やや上空から見下ろす
    set_camera_view(
        eye=np.array([1.44, -1.8, 3.2]),
        target=np.array([1.44, 0.72, 0.0]),
        camera_prim_path="/OmniverseKit_Persp"
    )

    world.reset()
    print("Isaac Sim initialized successfully. Rendering course in GUI...")

    screenshot_taken = False
    screenshot_path = str(models_dir / "isaac_sim_screenshot.png")

    frame_count = 0
    while simulation_app.is_running():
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
