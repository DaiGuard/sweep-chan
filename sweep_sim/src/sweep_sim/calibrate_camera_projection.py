"""Calculates camera intrinsics, extrinsics, and corner projections from Genesis camera."""

from __future__ import annotations

import json
from pathlib import Path
import genesis as gs
import numpy as np


def main():
    gs.init(backend=gs.cpu)
    scene = gs.Scene(show_viewer=False)

    cam_pos = (0.09, 0.09, 0.95)
    cam_lookat = (1.05, 0.53, 0.0)
    cam_res = (3280, 2464)
    cam_fov = 93.4

    cam = scene.add_camera(
        res=cam_res,
        pos=cam_pos,
        lookat=cam_lookat,
        fov=cam_fov,
        GUI=False,
    )
    scene.build()

    T = cam.transform
    K = cam.intrinsics
    E = cam.extrinsics

    print("=== Camera Calibration Matrices ===")
    print("Camera Transform T:\n", T)
    print("Intrinsics K:\n", K)
    print("Extrinsics E:\n", E)

    # 4 outer corners of the maze (Z=0.0, Z=0.02, Z=0.05)
    corners = [
        ("SW(0,0)", np.array([0.0, 0.0, 1.0])),
        ("SE(2.88,0)", np.array([2.88, 0.0, 1.0])),
        ("NE(2.88,1.44)", np.array([2.88, 1.44, 1.0])),
        ("NW(0,1.44)", np.array([0.0, 1.44, 1.0])),
    ]

    for z_level, label in [(0.0, "Z=0.0 (floor)"), (0.02, "Z=0.02 (ball center)"), (0.05, "Z=0.05 (wall top)")]:
        print(f"\nOuter Maze Corners at {label}:")
        pts = []
        for name, xy in corners:
            P_w = np.array([xy[0], xy[1], z_level, 1.0])
            P_cam = E @ P_w
            u = (K[0, 0] * P_cam[0] / P_cam[2]) + K[0, 2]
            v = (K[1, 1] * P_cam[1] / P_cam[2]) + K[1, 2]
            pts.append([round(float(u), 1), round(float(v), 1)])
            print(f"  {name}: (u={u:.1f}, v={v:.1f})")
        print(f"  Matrix format:\n{pts}")


if __name__ == "__main__":
    main()
