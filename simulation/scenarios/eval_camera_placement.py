"""
MuJoCo quantitative evaluation of sweep-agent external camera placement.

Evaluates a grid of camera heights (Z_cam) and downward pitch angles (theta)
across straight-corridor far/near ball detection, T-junction wall/post visibility,
pose perturbation robustness, fixed-mount +/-2 deg tolerance, chassis self-occlusion,
and arm envelope occlusion.

Usage:
    cd simulation
    MUJOCO_GL=egl uv run python scenarios/eval_camera_placement.py
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import mujoco
import numpy as np
from PIL import Image, ImageDraw

# ---------------------------------------------------------------------------
# Optical & Robot Geometry Constants (units documented explicitly)
# ---------------------------------------------------------------------------
IMG_W = 320
IMG_H = 240
DFOV_DEG = 66.0  # Seeed XIAO ESP32S3 Sense (OV2640/OV3660 standard 4:3 lens)
VFOV_DEG = 2.0 * math.degrees(
    math.atan(math.tan(math.radians(DFOV_DEG / 2.0)) * 3.0 / 5.0)
)  # 42.58 deg
HFOV_DEG = 2.0 * math.degrees(
    math.atan(math.tan(math.radians(DFOV_DEG / 2.0)) * 4.0 / 5.0)
)  # 54.90 deg
FY_PX = (IMG_H / 2.0) / math.tan(math.radians(VFOV_DEG / 2.0))
FX_PX = FY_PX
CX_PX = IMG_W / 2.0
CY_PX = IMG_H / 2.0

BALL_RADIUS_M = 0.035  # phi 70 mm yellow foam ball
WALL_HEIGHT_M = 0.050  # 50 mm official maze wall height
CELL_PITCH_M = 0.180   # 180 mm cell pitch
WALL_THICK_M = 0.012   # 12 mm wall/post thickness

# Sweep grid
Z_CAM_MM_LIST = [60.0, 70.0, 80.0, 90.0]
PITCH_DEG_LIST = [15.0, 18.0, 20.0, 22.0, 25.0, 28.0]
PRIMARY_X_CAM_MM = 40.0  # Flush with M5Stack CoreS3 front face (+41.4 mm)
RECESSED_X_CAM_MM = 32.0  # Recessed behind M5Stack front face (sensitivity check)
PITCH_TOL_DEG = 2.0

# Pass thresholds
MIN_PHYSICAL_Z_MM = 68.0  # M5Stack top is 65.5 mm; Z=60 mm physically collides
MIN_FAR_BALL_BOX_PX = 14
MIN_NEAR_BALL_VIS_RATIO = 0.85
MAX_D_MIN_WALL_BOTH_MM = 220.0
MAX_CHASSIS_OCCL_PCT = 3.0
MIN_PERTURB_WALL_EDGE_PX = 40

OUT_DIR = Path(__file__).resolve().parent / "out" / "camera_placement"
MODELS_DIR = Path(__file__).resolve().parent.parent / "models"


def pitch_to_cam_rot_robot(pitch_deg: float) -> np.ndarray:
    """Return 3x3 rotation matrix R_rc mapping camera-local coords to robot frame.

    MuJoCo camera looks along -Z_cam, with +X_cam right and +Y_cam up.
    Robot frame: +X forward, +Y left, +Z up.
    """
    th = math.radians(pitch_deg)
    return np.array(
        [
            [0.0, math.sin(th), -math.cos(th)],
            [-1.0, 0.0, 0.0],
            [0.0, math.cos(th), math.sin(th)],
        ],
        dtype=np.float64,
    )


def pitch_to_quat(pitch_deg: float) -> np.ndarray:
    """Return MuJoCo [w, x, y, z] quaternion for front_cam at downward pitch_deg."""
    R = pitch_to_cam_rot_robot(pitch_deg)
    q = np.zeros(4, dtype=np.float64)
    mujoco.mju_mat2Quat(q, R.flatten())
    return q


def build_eval_xml(scene_kind: str, include_arm: str = "none") -> str:
    """Build parametric MJCF XML string for 'straight' or 'tjunction' evaluation.

    Uses exact CAD-measured chassis geoms (matching models/sweep-agent.xml) and
    official 180mm maze dimensions (matching models/field_scene.xml).
    """
    assert scene_kind in ("straight", "tjunction")
    assert include_arm in ("none", "lowered", "raised")

    ball_stl = (MODELS_DIR.parent / "assets" / "ball" / "ball.stl").resolve()

    if scene_kind == "straight":
        maze_geoms = """
    <!-- Straight 6-cell corridor: X in [-0.09, 0.99] m, clear width 168 mm -->
    <geom name="wall_left_body" type="box" pos="0.45 0.090 0.0235" size="0.540 0.006 0.0235" material="wall_white" />
    <geom name="wall_left_top" type="box" pos="0.45 0.090 0.0485" size="0.540 0.006 0.0015" material="wall_red_top" />
    <geom name="wall_right_body" type="box" pos="0.45 -0.090 0.0235" size="0.540 0.006 0.0235" material="wall_white" />
    <geom name="wall_right_top" type="box" pos="0.45 -0.090 0.0485" size="0.540 0.006 0.0015" material="wall_red_top" />
    <geom name="wall_end_body" type="box" pos="0.990 0.0 0.0235" size="0.006 0.096 0.0235" material="wall_white" />
    <geom name="wall_end_top" type="box" pos="0.990 0.0 0.0485" size="0.006 0.096 0.0015" material="wall_red_top" />
    <geom name="post_090_L" type="box" pos="0.090 0.090 0.0235" size="0.0061 0.0061 0.0235" material="post_white" />
    <geom name="post_090_R" type="box" pos="0.090 -0.090 0.0235" size="0.0061 0.0061 0.0235" material="post_white" />
    <geom name="post_270_L" type="box" pos="0.270 0.090 0.0235" size="0.0061 0.0061 0.0235" material="post_white" />
    <geom name="post_270_R" type="box" pos="0.270 -0.090 0.0235" size="0.0061 0.0061 0.0235" material="post_white" />
    <geom name="post_450_L" type="box" pos="0.450 0.090 0.0235" size="0.0061 0.0061 0.0235" material="post_white" />
    <geom name="post_450_R" type="box" pos="0.450 -0.090 0.0235" size="0.0061 0.0061 0.0235" material="post_white" />
    <geom name="post_630_L" type="box" pos="0.630 0.090 0.0235" size="0.0061 0.0061 0.0235" material="post_white" />
    <geom name="post_630_R" type="box" pos="0.630 -0.090 0.0235" size="0.0061 0.0061 0.0235" material="post_white" />
    <geom name="post_810_L" type="box" pos="0.810 0.090 0.0235" size="0.0061 0.0061 0.0235" material="post_white" />
    <geom name="post_810_R" type="box" pos="0.810 -0.090 0.0235" size="0.0061 0.0061 0.0235" material="post_white" />
"""
    else:
        # T-junction: approach corridor X in [-0.09, +0.09], cross corridor X in [0.09, 0.27],
        # front wall at X = 0.270 spanning Y in [-0.45, +0.45]
        maze_geoms = """
    <!-- Approach corridor side walls: X in [-0.09, +0.09] -->
    <geom name="wall_left_body" type="box" pos="0.000 0.090 0.0235" size="0.090 0.006 0.0235" material="wall_white" />
    <geom name="wall_left_top" type="box" pos="0.000 0.090 0.0485" size="0.090 0.006 0.0015" material="wall_red_top" />
    <geom name="wall_right_body" type="box" pos="0.000 -0.090 0.0235" size="0.090 0.006 0.0235" material="wall_white" />
    <geom name="wall_right_top" type="box" pos="0.000 -0.090 0.0485" size="0.090 0.006 0.0015" material="wall_red_top" />

    <!-- Branch rear walls along X=0.090 outward Y=[0.09, 0.45] & [-0.45, -0.09] -->
    <geom name="wall_branch_rear_L" type="box" pos="0.090 0.270 0.0235" size="0.006 0.180 0.0235" material="wall_white" />
    <geom name="wall_branch_rear_L_top" type="box" pos="0.090 0.270 0.0485" size="0.006 0.180 0.0015" material="wall_red_top" />
    <geom name="wall_branch_rear_R" type="box" pos="0.090 -0.270 0.0235" size="0.006 0.180 0.0235" material="wall_white" />
    <geom name="wall_branch_rear_R_top" type="box" pos="0.090 -0.270 0.0485" size="0.006 0.180 0.0015" material="wall_red_top" />

    <!-- T-junction front wall at X=0.270 spanning Y=[-0.45, +0.45] -->
    <geom name="wall_front_body" type="box" pos="0.270 0.0 0.0235" size="0.006 0.450 0.0235" material="wall_white" />
    <geom name="wall_front_top" type="box" pos="0.270 0.0 0.0485" size="0.006 0.450 0.0015" material="wall_red_top" />

    <!-- T-junction grid posts -->
    <geom name="post_090_L" type="box" pos="0.090 0.090 0.0235" size="0.0061 0.0061 0.0235" material="post_white" />
    <geom name="post_090_R" type="box" pos="0.090 -0.090 0.0235" size="0.0061 0.0061 0.0235" material="post_white" />
    <geom name="post_270_L" type="box" pos="0.270 0.090 0.0235" size="0.0061 0.0061 0.0235" material="post_white" />
    <geom name="post_270_R" type="box" pos="0.270 -0.090 0.0235" size="0.0061 0.0061 0.0235" material="post_white" />
    <geom name="post_270_LL" type="box" pos="0.270 0.270 0.0235" size="0.0061 0.0061 0.0235" material="post_white" />
    <geom name="post_270_RR" type="box" pos="0.270 -0.270 0.0235" size="0.0061 0.0061 0.0235" material="post_white" />
"""

    arm_geom = ""
    if include_arm == "lowered":
        arm_geom = """
      <geom name="arm_envelope" type="box" pos="0.080 0.0 0.0275" size="0.025 0.045 0.0175" material="mat_arm_grasp" contype="0" conaffinity="0" />"""
    elif include_arm == "raised":
        arm_geom = """
      <geom name="arm_envelope" type="box" pos="0.0125 0.0 0.125" size="0.0225 0.030 0.020" material="mat_arm_carry" contype="0" conaffinity="0" />"""

    return f"""<mujoco model="eval_{scene_kind}">
  <compiler angle="radian" coordinate="local" />
  <visual>
    <global offwidth="640" offheight="480" />
    <headlight ambient="0.35 0.35 0.35" diffuse="0.55 0.55 0.55" specular="0.1 0.1 0.1" />
  </visual>
  <asset>
    <mesh name="ball_mesh" file="{ball_stl}" scale="0.001 0.001 0.001" />
    <material name="ball_yellow_foam" rgba="0.98 0.84 0.08 1.0" specular="0.10" shininess="0.15" />
    <material name="floor_matte" rgba="0.14 0.14 0.16 1.0" specular="0.05" shininess="0.1" />
    <material name="wall_white" rgba="0.90 0.90 0.90 1.0" specular="0.1" shininess="0.15" />
    <material name="wall_red_top" rgba="0.82 0.15 0.15 1.0" specular="0.1" shininess="0.2" />
    <material name="post_white" rgba="0.84 0.84 0.86 1.0" specular="0.1" shininess="0.15" />
    <material name="mat_m5stack" rgba="0.88 0.89 0.91 1.0" specular="0.3" shininess="0.3" />
    <material name="mat_pcb_green" rgba="0.10 0.42 0.22 1.0" specular="0.2" shininess="0.2" />
    <material name="mat_tire" rgba="0.12 0.12 0.13 1.0" specular="0.1" shininess="0.1" />
    <material name="mat_motor" rgba="0.45 0.47 0.50 1.0" specular="0.3" shininess="0.3" />
    <material name="mat_battery" rgba="0.16 0.46 0.78 1.0" specular="0.2" shininess="0.2" />
    <material name="mat_servo" rgba="0.32 0.34 0.38 1.0" specular="0.2" shininess="0.2" />
    <material name="mat_arm_grasp" rgba="0.95 0.42 0.10 0.85" specular="0.1" shininess="0.1" />
    <material name="mat_arm_carry" rgba="0.20 0.72 0.90 0.85" specular="0.1" shininess="0.1" />
  </asset>
  <worldbody>
    <light name="overhead_1" pos="0.45 0.0 1.5" dir="0 0 -1" diffuse="0.7 0.7 0.7" ambient="0.25 0.25 0.25" />
    <light name="overhead_2" pos="0.0 0.0 1.2" dir="0.2 0 -1" diffuse="0.35 0.35 0.35" />
    <geom name="floor" type="plane" pos="0.5 0.0 0.0" size="3.0 2.0 0.05" material="floor_matte" />
    {maze_geoms}
    <body name="ball" pos="0.720 0.0 0.035">
      <freejoint name="ball_freejoint" />
      <inertial pos="0 0 0" mass="0.019" diaginertia="9.31e-6 9.31e-6 9.31e-6" />
      <geom name="ball_visual" type="mesh" mesh="ball_mesh" material="ball_yellow_foam" contype="0" conaffinity="0" group="0" />
    </body>
    <body name="sweep_agent" pos="0 0 0">
      <freejoint name="robot_freejoint" />
      <inertial pos="0.005 0.0 0.032" mass="0.45" diaginertia="3.0e-4 3.0e-4 4.0e-4" />
      <geom name="chassis_m5stack" type="box" pos="0.0331 -0.0001 0.0385" size="0.0083 0.0271 0.0270" material="mat_m5stack" />
      <geom name="chassis_sensor_board" type="box" pos="0.0270 0.0 0.0067" size="0.0125 0.0375 0.0040" material="mat_pcb_green" />
      <geom name="chassis_wheel_left" type="cylinder" pos="0.0053 0.0511 0.02574" euler="1.5707963 0 0" size="0.02574 0.0054" material="mat_tire" />
      <geom name="chassis_wheel_right" type="cylinder" pos="0.0053 -0.0511 0.02574" euler="1.5707963 0 0" size="0.02574 0.0054" material="mat_tire" />
      <geom name="chassis_motor_left" type="box" pos="0.00165 0.03555 0.02505" size="0.02415 0.00895 0.02115" material="mat_motor" />
      <geom name="chassis_motor_right" type="box" pos="0.00165 -0.03555 0.02505" size="0.02415 0.00895 0.02115" material="mat_motor" />
      <geom name="chassis_battery" type="box" pos="-0.0261 0.0 0.0337" size="0.0121 0.0240 0.0187" material="mat_battery" />
      <geom name="chassis_servo_sts3032" type="box" pos="0.00555 0.01475 0.0738" size="0.01625 0.01595 0.0060" material="mat_servo" />
      {arm_geom}
      <camera name="front_cam" pos="0.040 0.0 0.080" xyaxes="0 -1 0 0.3420201 0 0.9396926" fovy="{VFOV_DEG:.4f}" />
    </body>
  </worldbody>
</mujoco>
"""


@dataclass
class SceneHandle:
    model: mujoco.MjModel
    data: mujoco.MjData
    renderer: mujoco.Renderer
    cam_id: int
    robot_qpos_adr: int
    ball_qpos_adr: int
    geom_ids: dict[str, int]
    chassis_ids: set[int]
    left_wall_ids: set[int]
    right_wall_ids: set[int]
    front_wall_ids: set[int]
    post_ids: dict[str, int]
    floor_id: int
    ball_id: int
    arm_id: int | None
    orig_chassis_rgba: dict[int, np.ndarray]

    def set_camera(self, x_mm: float, y_mm: float, z_mm: float, pitch_deg: float) -> None:
        self.model.cam_pos[self.cam_id] = [x_mm / 1000.0, y_mm / 1000.0, z_mm / 1000.0]
        self.model.cam_quat[self.cam_id] = pitch_to_quat(pitch_deg)

    def set_poses(
        self,
        robot_xy_mm: tuple[float, float] = (0.0, 0.0),
        robot_yaw_deg: float = 0.0,
        ball_xyz_mm: tuple[float, float, float] = (720.0, 0.0, 35.0),
    ) -> None:
        self.data.qpos[self.robot_qpos_adr : self.robot_qpos_adr + 3] = [
            robot_xy_mm[0] / 1000.0,
            robot_xy_mm[1] / 1000.0,
            0.0,
        ]
        half_yaw = math.radians(robot_yaw_deg) / 2.0
        self.data.qpos[self.robot_qpos_adr + 3 : self.robot_qpos_adr + 7] = [
            math.cos(half_yaw),
            0.0,
            0.0,
            math.sin(half_yaw),
        ]
        self.data.qpos[self.ball_qpos_adr : self.ball_qpos_adr + 3] = [
            ball_xyz_mm[0] / 1000.0,
            ball_xyz_mm[1] / 1000.0,
            ball_xyz_mm[2] / 1000.0,
        ]
        self.data.qpos[self.ball_qpos_adr + 3 : self.ball_qpos_adr + 7] = [1.0, 0.0, 0.0, 0.0]
        mujoco.mj_forward(self.model, self.data)

    def set_chassis_visible(self, visible: bool) -> None:
        for gid in self.chassis_ids:
            if visible:
                self.model.geom_rgba[gid] = self.orig_chassis_rgba[gid]
            else:
                self.model.geom_rgba[gid, 3] = 0.0

    def render_rgb_and_seg(self) -> tuple[np.ndarray, np.ndarray]:
        self.renderer.disable_segmentation_rendering()
        self.renderer.update_scene(self.data, camera="front_cam")
        rgb = self.renderer.render().copy()
        self.renderer.enable_segmentation_rendering()
        self.renderer.update_scene(self.data, camera="front_cam")
        seg = self.renderer.render()[:, :, 0].copy()
        self.renderer.disable_segmentation_rendering()
        return rgb, seg

    def render_seg_only(self) -> np.ndarray:
        self.renderer.enable_segmentation_rendering()
        self.renderer.update_scene(self.data, camera="front_cam")
        seg = self.renderer.render()[:, :, 0].copy()
        self.renderer.disable_segmentation_rendering()
        return seg


def make_scene(scene_kind: str, include_arm: str = "none") -> SceneHandle:
    xml = build_eval_xml(scene_kind, include_arm=include_arm)
    model = mujoco.MjModel.from_xml_string(xml)
    data = mujoco.MjData(model)
    renderer = mujoco.Renderer(model, IMG_H, IMG_W)

    cam_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, "front_cam")
    r_jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "robot_freejoint")
    b_jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "ball_freejoint")
    robot_qpos_adr = int(model.jnt_qposadr[r_jid])
    ball_qpos_adr = int(model.jnt_qposadr[b_jid])

    geom_ids: dict[str, int] = {}
    chassis_ids: set[int] = set()
    left_wall_ids: set[int] = set()
    right_wall_ids: set[int] = set()
    front_wall_ids: set[int] = set()
    post_ids: dict[str, int] = {}
    orig_chassis_rgba: dict[int, np.ndarray] = {}

    for gid in range(model.ngeom):
        name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, gid)
        if not name:
            continue
        geom_ids[name] = gid
        if name.startswith("chassis_"):
            chassis_ids.add(gid)
            orig_chassis_rgba[gid] = model.geom_rgba[gid].copy()
        elif name.startswith("wall_left"):
            left_wall_ids.add(gid)
        elif name.startswith("wall_right"):
            right_wall_ids.add(gid)
        elif name.startswith("wall_front") or name.startswith("wall_end"):
            front_wall_ids.add(gid)
        elif name.startswith("post_"):
            post_ids[name] = gid

    arm_id = geom_ids.get("arm_envelope")
    return SceneHandle(
        model=model,
        data=data,
        renderer=renderer,
        cam_id=cam_id,
        robot_qpos_adr=robot_qpos_adr,
        ball_qpos_adr=ball_qpos_adr,
        geom_ids=geom_ids,
        chassis_ids=chassis_ids,
        left_wall_ids=left_wall_ids,
        right_wall_ids=right_wall_ids,
        front_wall_ids=front_wall_ids,
        post_ids=post_ids,
        floor_id=geom_ids["floor"],
        ball_id=geom_ids["ball_visual"],
        arm_id=arm_id,
        orig_chassis_rgba=orig_chassis_rgba,
    )


def wall_floor_border_mask(seg: np.ndarray, target_ids: set[int], floor_id: int) -> np.ndarray:
    """Return boolean mask of target_ids pixels touching a floor pixel (4-connected)."""
    target = np.isin(seg, list(target_ids))
    floor = seg == floor_id
    adj_floor = np.zeros_like(floor)
    adj_floor[1:, :] |= floor[:-1, :]
    adj_floor[:-1, :] |= floor[1:, :]
    adj_floor[:, 1:] |= floor[:, :-1]
    adj_floor[:, :-1] |= floor[:, 1:]
    return target & adj_floor


def project_pixels_to_floor(
    mask: np.ndarray, cam_pos_w: np.ndarray, R_wc: np.ndarray
) -> np.ndarray:
    """Intersect camera rays for masked pixels with Z=0 floor plane; return (N, 3) meters."""
    vs, us = np.nonzero(mask)
    if len(vs) == 0:
        return np.zeros((0, 3), dtype=np.float64)
    dx = (us + 0.5 - CX_PX) / FX_PX
    dy = -(vs + 0.5 - CY_PX) / FY_PX
    dz = -np.ones_like(dx)
    dirs_c = np.stack([dx, dy, dz], axis=1)
    dirs_w = dirs_c @ R_wc.T
    valid = dirs_w[:, 2] < -1e-4
    dirs_w = dirs_w[valid]
    if len(dirs_w) == 0:
        return np.zeros((0, 3), dtype=np.float64)
    t = -cam_pos_w[2] / dirs_w[:, 2]
    t_pos = t > 0
    return cam_pos_w[None, :] + t[t_pos, None] * dirs_w[t_pos]


def expected_unclipped_ball_pixels(dist_m: float) -> float:
    """Exact theoretical projected disk pixel area of r=35mm sphere at distance dist_m."""
    if dist_m <= BALL_RADIUS_M:
        return float(IMG_W * IMG_H)
    sin_a = BALL_RADIUS_M / dist_m
    tan_a = sin_a / math.sqrt(1.0 - sin_a * sin_a)
    r_px = FY_PX * tan_a
    return math.pi * r_px * r_px


def measure_ball(seg: np.ndarray, ball_id: int, cam_pos_m: np.ndarray, ball_pos_m: np.ndarray) -> dict[str, Any]:
    mask = seg == ball_id
    px = int(mask.sum())
    dist_m = float(np.linalg.norm(ball_pos_m - cam_pos_m))
    exp_px = expected_unclipped_ball_pixels(dist_m)
    if px == 0:
        return {
            "px": 0,
            "w_px": 0,
            "h_px": 0,
            "occ_pct": 0.0,
            "vis_ratio": 0.0,
            "top_clipped": True,
            "bottom_clipped": False,
            "bbox": None,
        }
    vs, us = np.nonzero(mask)
    ymin, ymax = int(vs.min()), int(vs.max())
    xmin, xmax = int(us.min()), int(us.max())
    return {
        "px": px,
        "w_px": xmax - xmin + 1,
        "h_px": ymax - ymin + 1,
        "occ_pct": round(100.0 * px / (IMG_W * IMG_H), 2),
        "vis_ratio": round(min(1.0, px / max(exp_px, 1.0)), 3),
        "top_clipped": bool(ymin == 0),
        "bottom_clipped": bool(ymax == IMG_H - 1),
        "bbox": [xmin, ymin, xmax, ymax],
    }


def evaluate_configuration(
    straight_scene: SceneHandle,
    t_scene: SceneHandle,
    x_cam_mm: float,
    z_cam_mm: float,
    pitch_deg: float,
) -> dict[str, Any]:
    """Run Scenes A, B, C, D + chassis occlusion for a single (x, z, pitch)."""
    straight_scene.set_camera(x_cam_mm, 0.0, z_cam_mm, pitch_deg)
    t_scene.set_camera(x_cam_mm, 0.0, z_cam_mm, pitch_deg)

    cam_pos_w = np.array([x_cam_mm / 1000.0, 0.0, z_cam_mm / 1000.0], dtype=np.float64)
    R_wc = pitch_to_cam_rot_robot(pitch_deg)

    # --- Scene A: Far ball at X=720mm ---
    straight_scene.set_chassis_visible(True)
    straight_scene.set_poses((0.0, 0.0), 0.0, (720.0, 0.0, 35.0))
    seg_a = straight_scene.render_seg_only()
    ball_a = measure_ball(
        seg_a, straight_scene.ball_id, cam_pos_w, np.array([0.720, 0.0, 0.035])
    )
    chassis_px = int(np.isin(seg_a, list(straight_scene.chassis_ids)).sum())
    chassis_occl_pct = round(100.0 * chassis_px / (IMG_W * IMG_H), 2)

    # Side wall-floor boundaries
    l_mask = wall_floor_border_mask(
        seg_a, straight_scene.left_wall_ids, straight_scene.floor_id
    )
    r_mask = wall_floor_border_mask(
        seg_a, straight_scene.right_wall_ids, straight_scene.floor_id
    )
    l_pts = project_pixels_to_floor(l_mask, cam_pos_w, R_wc)
    r_pts = project_pixels_to_floor(r_mask, cam_pos_w, R_wc)

    d_min_left = float(l_pts[:, 0].min() * 1000.0) if len(l_pts) else 9999.0
    d_min_right = float(r_pts[:, 0].min() * 1000.0) if len(r_pts) else 9999.0
    d_min_both = round(max(d_min_left, d_min_right), 1)
    edge_len_left = float((l_pts[:, 0].max() - l_pts[:, 0].min()) * 1000.0) if len(l_pts) >= 2 else 0.0
    edge_len_right = float((r_pts[:, 0].max() - r_pts[:, 0].min()) * 1000.0) if len(r_pts) >= 2 else 0.0
    wall_edge_px_a = int(l_mask.sum() + r_mask.sum())

    # --- Scene B: Near balls (190, 150, 115 mm) ---
    near_metrics: dict[str, dict[str, Any]] = {}
    for bx_mm in (190.0, 150.0, 115.0):
        straight_scene.set_poses((0.0, 0.0), 0.0, (bx_mm, 0.0, 35.0))
        seg_b = straight_scene.render_seg_only()
        m_b = measure_ball(
            seg_b, straight_scene.ball_id, cam_pos_w, np.array([bx_mm / 1000.0, 0.0, 0.035])
        )
        near_metrics[f"b_{int(bx_mm)}"] = m_b

    # --- Scene C: T-junction (front wall at X=270mm, ball parked away) ---
    t_scene.set_poses((0.0, 0.0), 0.0, (2.5, 0.0, 0.035))
    seg_c = t_scene.render_seg_only()
    f_mask = wall_floor_border_mask(
        seg_c, t_scene.front_wall_ids, t_scene.floor_id
    )
    f_pts = project_pixels_to_floor(f_mask, cam_pos_w, R_wc)
    front_span_mm = (
        round(float((f_pts[:, 1].max() - f_pts[:, 1].min()) * 1000.0), 1)
        if len(f_pts) >= 2
        else 0.0
    )
    post_vis: dict[str, int] = {}
    for pname, pid in t_scene.post_ids.items():
        pm = wall_floor_border_mask(seg_c, {pid}, t_scene.floor_id)
        post_vis[pname] = int(pm.sum())
    near_posts_ok = post_vis.get("post_090_L", 0) >= 2 and post_vis.get("post_090_R", 0) >= 2
    far_posts_ok = post_vis.get("post_270_L", 0) >= 2 and post_vis.get("post_270_R", 0) >= 2

    # --- Scene D: Pose perturbations ---
    perturb_cases = [
        (-20.0, 0.0),
        (20.0, 0.0),
        (0.0, -10.0),
        (0.0, 10.0),
        (-20.0, -10.0),
        (-20.0, 10.0),
        (20.0, -10.0),
        (20.0, 10.0),
    ]
    worst_edge_px = 10**9
    both_walls_all_ok = True
    for dy_mm, dyaw_deg in perturb_cases:
        straight_scene.set_poses((0.0, dy_mm), dyaw_deg, (720.0, 0.0, 35.0))
        seg_d = straight_scene.render_seg_only()
        lm = wall_floor_border_mask(seg_d, straight_scene.left_wall_ids, straight_scene.floor_id)
        rm = wall_floor_border_mask(seg_d, straight_scene.right_wall_ids, straight_scene.floor_id)
        lpx, rpx = int(lm.sum()), int(rm.sum())
        worst_edge_px = min(worst_edge_px, lpx + rpx)
        if lpx < 10 or rpx < 10:
            both_walls_all_ok = False

    return {
        "x_cam_mm": x_cam_mm,
        "z_cam_mm": z_cam_mm,
        "pitch_deg": pitch_deg,
        "chassis_occl_pct": chassis_occl_pct,
        "scene_a_far": ball_a,
        "d_min_wall_both_mm": d_min_both,
        "wall_edge_px_a": wall_edge_px_a,
        "wall_edge_len_mm_a": round(edge_len_left + edge_len_right, 1),
        "scene_b": near_metrics,
        "scene_c_t": {
            "front_wall_edge_px": int(f_mask.sum()),
            "front_wall_span_mm": front_span_mm,
            "near_posts_ok": near_posts_ok,
            "far_posts_ok": far_posts_ok,
            "post_edge_px": post_vis,
        },
        "scene_d_perturb": {
            "worst_wall_edge_px": int(worst_edge_px),
            "both_walls_all_ok": both_walls_all_ok,
        },
    }


def check_pass(m: dict[str, Any]) -> tuple[bool, list[str]]:
    """Check hard engineering pass criteria on a single evaluation record."""
    reasons: list[str] = []
    if m["z_cam_mm"] < MIN_PHYSICAL_Z_MM:
        reasons.append(f"Z={m['z_cam_mm']}mm<M5Stack_top(65.5mm)")
    far = m["scene_a_far"]
    if far["top_clipped"]:
        reasons.append("far_720_top_clipped")
    if far["w_px"] < MIN_FAR_BALL_BOX_PX or far["h_px"] < MIN_FAR_BALL_BOX_PX:
        reasons.append(f"far_small({far['w_px']}x{far['h_px']})")
    if m["scene_b"]["b_150"]["vis_ratio"] < MIN_NEAR_BALL_VIS_RATIO:
        reasons.append(f"b150_vis={m['scene_b']['b_150']['vis_ratio']}")
    if m["scene_b"]["b_190"]["vis_ratio"] < MIN_NEAR_BALL_VIS_RATIO:
        reasons.append(f"b190_vis={m['scene_b']['b_190']['vis_ratio']}")
    if m["d_min_wall_both_mm"] > MAX_D_MIN_WALL_BOTH_MM:
        reasons.append(f"d_min_both={m['d_min_wall_both_mm']}mm>{MAX_D_MIN_WALL_BOTH_MM}")
    if not m["scene_c_t"]["far_posts_ok"] or m["scene_c_t"]["front_wall_edge_px"] < 40:
        reasons.append("tjunc_front_or_posts_clipped")
    if m["scene_d_perturb"]["worst_wall_edge_px"] < MIN_PERTURB_WALL_EDGE_PX or not m["scene_d_perturb"]["both_walls_all_ok"]:
        reasons.append("perturb_wall_loss")
    if m["chassis_occl_pct"] >= MAX_CHASSIS_OCCL_PCT:
        reasons.append(f"chassis_occl={m['chassis_occl_pct']}%")
    return (len(reasons) == 0), reasons


def compute_fov_rays_mm(x_cam_mm: float, z_cam_mm: float, pitch_deg: float) -> dict[str, Any]:
    """Compute exact vertical FOV ray heights Z(X) and floor intersection distances."""
    half_vfov = VFOV_DEG / 2.0
    ang_top = pitch_deg - half_vfov    # downward angle of top ray (negative = upward)
    ang_bot = pitch_deg + half_vfov    # downward angle of bottom ray
    x_floor_near = x_cam_mm + z_cam_mm / math.tan(math.radians(ang_bot))
    x_floor_center = x_cam_mm + z_cam_mm / math.tan(math.radians(pitch_deg))
    x_floor_far = (
        x_cam_mm + z_cam_mm / math.tan(math.radians(ang_top))
        if ang_top > 0.1
        else float("inf")
    )
    keepout = {}
    for x_mm in (50.0, 75.0, 100.0, 120.0, 150.0):
        dx = x_mm - x_cam_mm
        z_bot = z_cam_mm - dx * math.tan(math.radians(ang_bot))
        z_top = z_cam_mm - dx * math.tan(math.radians(ang_top))
        keepout[int(x_mm)] = {
            "z_fov_bottom_mm": round(z_bot, 1),
            "z_fov_top_mm": round(z_top, 1),
        }
    return {
        "ang_top_deg": round(ang_top, 2),
        "ang_bot_deg": round(ang_bot, 2),
        "x_floor_near_mm": round(x_floor_near, 1),
        "x_floor_center_mm": round(x_floor_center, 1),
        "x_floor_far_mm": round(x_floor_far, 1) if math.isfinite(x_floor_far) else "inf",
        "keepout_at_x_mm": keepout,
    }


def evaluate_arm_occlusion(x_cam_mm: float, z_cam_mm: float, pitch_deg: float) -> dict[str, Any]:
    """Measure image and ROI occlusion by lowered_grasp and raised_carry arm envelopes."""
    results: dict[str, Any] = {}
    for mode in ("lowered", "raised"):
        sc = make_scene("straight", include_arm=mode)
        sc.set_camera(x_cam_mm, 0.0, z_cam_mm, pitch_deg)
        sc.set_poses((0.0, 0.0), 0.0, (720.0, 0.0, 35.0))
        seg_a = sc.render_seg_only()
        arm_px_a = int((seg_a == sc.arm_id).sum()) if sc.arm_id is not None else 0

        sc.set_poses((0.0, 0.0), 0.0, (150.0, 0.0, 35.0))
        seg_b = sc.render_seg_only()
        arm_px_b = int((seg_b == sc.arm_id).sum()) if sc.arm_id is not None else 0
        ball_b = measure_ball(seg_b, sc.ball_id, np.array([x_cam_mm/1000, 0, z_cam_mm/1000]), np.array([0.150, 0, 0.035]))

        results[mode] = {
            "frame_occl_pct": round(100.0 * arm_px_a / (IMG_W * IMG_H), 2),
            "b150_vis_ratio_with_arm": ball_b["vis_ratio"],
            "arm_px_b150": arm_px_b,
        }
    return results


def annotate_render(
    rgb: np.ndarray,
    seg: np.ndarray,
    scene: SceneHandle,
    title: str,
    subtitle: str,
    ball_info: dict[str, Any] | None = None,
) -> Image.Image:
    """Create annotated 320x240 PIL image highlighting wall-floor edges & ball bbox."""
    img_arr = rgb.copy()
    edge_mask = np.zeros((IMG_H, IMG_W), dtype=bool)
    wall_sets = scene.left_wall_ids | scene.right_wall_ids | scene.front_wall_ids | set(scene.post_ids.values())
    edge_mask |= wall_floor_border_mask(seg, wall_sets, scene.floor_id)
    # Highlight detected floor-wall boundary pixels in bright cyan
    img_arr[edge_mask] = [0, 245, 255]

    im = Image.fromarray(img_arr)
    draw = ImageDraw.Draw(im)
    if ball_info and ball_info["bbox"] is not None:
        x0, y0, x1, y1 = ball_info["bbox"]
        color = (255, 60, 60) if (ball_info["top_clipped"] or ball_info["bottom_clipped"]) else (80, 255, 80)
        draw.rectangle([x0, y0, x1, y1], outline=color, width=2)
    # Crosshair at optical center
    cx, cy = int(CX_PX), int(CY_PX)
    draw.line([(cx - 6, cy), (cx + 6, cy)], fill=(255, 255, 255), width=1)
    draw.line([(cx, cy - 6), (cx, cy + 6)], fill=(255, 255, 255), width=1)
    # Header bar
    draw.rectangle([0, 0, IMG_W, 28], fill=(15, 18, 24))
    draw.text((4, 2), title, fill=(255, 255, 255))
    draw.text((4, 15), subtitle, fill=(190, 225, 255))
    return im


def build_top3_contact_sheet(
    top3: list[dict[str, Any]],
    straight_scene: SceneHandle,
    t_scene: SceneHandle,
    out_path: Path,
) -> None:
    """Render 3 rows (top 3 candidates) x 4 cols (Scene A, B_150, C, D worst) contact sheet."""
    cols = 4
    rows = len(top3)
    pad = 8
    header_h = 34
    canvas = Image.new("RGB", (cols * IMG_W + (cols + 1) * pad, rows * IMG_H + (rows + 1) * pad + header_h), (24, 27, 34))
    draw = ImageDraw.Draw(canvas)
    draw.text(
        (pad, 10),
        "Top 3 Camera Placement Candidates | Cyan = Detected Wall-Floor Boundary | Box = Yellow Ball (Green=OK, Red=Clipped)",
        fill=(240, 245, 255),
    )

    for r_idx, cand in enumerate(top3):
        z_mm = cand["z_cam_mm"]
        th = cand["pitch_deg"]
        x_mm = cand["x_cam_mm"]
        straight_scene.set_camera(x_mm, 0.0, z_mm, th)
        t_scene.set_camera(x_mm, 0.0, z_mm, th)
        cam_w = np.array([x_mm / 1000.0, 0.0, z_mm / 1000.0])

        # Col 0: Scene A (720 mm)
        straight_scene.set_poses((0.0, 0.0), 0.0, (720.0, 0.0, 35.0))
        rgb_a, seg_a = straight_scene.render_rgb_and_seg()
        b_a = measure_ball(seg_a, straight_scene.ball_id, cam_w, np.array([0.720, 0.0, 0.035]))
        im_a = annotate_render(
            rgb_a, seg_a, straight_scene,
            f"#{r_idx+1} Z={int(z_mm)}mm Pitch={int(th)}deg | Scene A (720mm)",
            f"Ball {b_a['w_px']}x{b_a['h_px']}px | d_wall_both={cand['d_min_wall_both_mm']}mm",
            b_a,
        )

        # Col 1: Scene B (150 mm)
        straight_scene.set_poses((0.0, 0.0), 0.0, (150.0, 0.0, 35.0))
        rgb_b, seg_b = straight_scene.render_rgb_and_seg()
        b_b = measure_ball(seg_b, straight_scene.ball_id, cam_w, np.array([0.150, 0.0, 0.035]))
        im_b = annotate_render(
            rgb_b, seg_b, straight_scene,
            f"Scene B (150mm) | Chassis={cand['chassis_occl_pct']}%",
            f"VisRatio={b_b['vis_ratio']*100:.1f}% ({b_b['w_px']}x{b_b['h_px']}px)",
            b_b,
        )

        # Col 2: Scene C (T-junction)
        t_scene.set_poses((0.0, 0.0), 0.0, (2.5, 0.0, 0.035))
        rgb_c, seg_c = t_scene.render_rgb_and_seg()
        im_c = annotate_render(
            rgb_c, seg_c, t_scene,
            "Scene C (T-Junction X_wall=270mm)",
            f"FrontEdge={cand['scene_c_t']['front_wall_edge_px']}px Span={cand['scene_c_t']['front_wall_span_mm']}mm",
        )

        # Col 3: Scene D (Perturbation dY=+20mm, dYaw=+10deg)
        straight_scene.set_poses((0.0, 20.0), 10.0, (720.0, 0.0, 35.0))
        rgb_d, seg_d = straight_scene.render_rgb_and_seg()
        b_d = measure_ball(seg_d, straight_scene.ball_id, cam_w, np.array([0.720, 0.0, 0.035]))
        im_d = annotate_render(
            rgb_d, seg_d, straight_scene,
            "Scene D (dY=+20mm, dYaw=+10deg)",
            f"WorstEdge={cand['scene_d_perturb']['worst_wall_edge_px']}px BothWalls={cand['scene_d_perturb']['both_walls_all_ok']}",
            b_d,
        )

        for c_idx, im in enumerate((im_a, im_b, im_c, im_d)):
            x0 = pad + c_idx * (IMG_W + pad)
            y0 = header_h + pad + r_idx * (IMG_H + pad)
            canvas.paste(im, (x0, y0))

    canvas.save(out_path)


def build_tolerance_and_occlusion_sheet(
    rec: dict[str, Any],
    straight_scene: SceneHandle,
    out_path: Path,
) -> None:
    """Create 2-row visual check for recommended config:
    Row 1: Pitch -2, Nominal, Pitch +2 in Scene A/B
    Row 2: Lowered grasp arm overlay, Raised carry arm overlay, Side-view schematic FOV diagram.
    """
    x_mm = rec["x_cam_mm"]
    z_mm = rec["z_cam_mm"]
    th = rec["pitch_deg"]
    pad = 8
    header_h = 34
    cols = 3
    rows = 2
    canvas = Image.new("RGB", (cols * IMG_W + (cols + 1) * pad, rows * IMG_H + (rows + 1) * pad + header_h), (24, 27, 34))
    draw = ImageDraw.Draw(canvas)
    draw.text(
        (pad, 10),
        f"Recommended Z={int(z_mm)}mm, Pitch={int(th)}deg | Fixed-Mount +/-2deg Tolerance & Arm Envelope Check",
        fill=(240, 245, 255),
    )

    cam_w = np.array([x_mm / 1000.0, 0.0, z_mm / 1000.0])

    # Row 0: Pitch - 2 (near check B_150), Nominal (Scene A), Pitch + 2 (far check Scene A)
    cases = [
        (th - 2.0, 150.0, f"Tol -2deg ({th-2:.0f}deg) | Near 150mm"),
        (th, 720.0, f"Nominal ({th:.0f}deg) | Far 720mm"),
        (th + 2.0, 720.0, f"Tol +2deg ({th+2:.0f}deg) | Far 720mm"),
    ]
    for c_idx, (p_deg, bx_mm, label) in enumerate(cases):
        straight_scene.set_camera(x_mm, 0.0, z_mm, p_deg)
        straight_scene.set_poses((0.0, 0.0), 0.0, (bx_mm, 0.0, 35.0))
        rgb, seg = straight_scene.render_rgb_and_seg()
        b = measure_ball(seg, straight_scene.ball_id, cam_w, np.array([bx_mm / 1000.0, 0.0, 0.035]))
        im = annotate_render(
            rgb, seg, straight_scene,
            label,
            f"Vis={b['vis_ratio']*100:.1f}% TopClip={b['top_clipped']} BotClip={b['bottom_clipped']}",
            b,
        )
        canvas.paste(im, (pad + c_idx * (IMG_W + pad), header_h + pad))

    # Row 1 Col 0: Lowered grasp arm check (Scene B 150mm)
    sc_low = make_scene("straight", include_arm="lowered")
    sc_low.set_camera(x_mm, 0.0, z_mm, th)
    sc_low.set_poses((0.0, 0.0), 0.0, (150.0, 0.0, 35.0))
    rgb_l, seg_l = sc_low.render_rgb_and_seg()
    b_l = measure_ball(seg_l, sc_low.ball_id, cam_w, np.array([0.150, 0.0, 0.035]))
    arm_l_pct = 100.0 * float((seg_l == sc_low.arm_id).sum()) / (IMG_W * IMG_H)
    im_l = annotate_render(
        rgb_l, seg_l, sc_low,
        "Arm Lowered Envelope (X=55..105, Z=10..45)",
        f"ArmOccl={arm_l_pct:.2f}% | Ball150 Vis={b_l['vis_ratio']*100:.1f}%",
        b_l,
    )
    canvas.paste(im_l, (pad, header_h + pad + IMG_H + pad))

    # Row 1 Col 1: Raised carry arm check (Scene A 720mm)
    sc_high = make_scene("straight", include_arm="raised")
    sc_high.set_camera(x_mm, 0.0, z_mm, th)
    sc_high.set_poses((0.0, 0.0), 0.0, (720.0, 0.0, 35.0))
    rgb_h, seg_h = sc_high.render_rgb_and_seg()
    b_h = measure_ball(seg_h, sc_high.ball_id, cam_w, np.array([0.720, 0.0, 0.035]))
    arm_h_pct = 100.0 * float((seg_h == sc_high.arm_id).sum()) / (IMG_W * IMG_H)
    im_h = annotate_render(
        rgb_h, seg_h, sc_high,
        "Arm Raised Carry (X=-10..35, Z=105..145)",
        f"ArmOccl={arm_h_pct:.2f}% | Ball720 Vis={b_h['vis_ratio']*100:.1f}%",
        b_h,
    )
    canvas.paste(im_h, (pad + (IMG_W + pad), header_h + pad + IMG_H + pad))

    # Row 1 Col 2: Side-view schematic (X in [-50, 780] mm, Z in [-10, 140] mm)
    sch = Image.new("RGB", (IMG_W, IMG_H), (18, 22, 28))
    sd = ImageDraw.Draw(sch)
    sd.text((6, 4), f"Side View FOV (X_cam={x_mm:.0f}, Z_cam={z_mm:.0f}, Pitch={th:.0f}deg)", fill=(255, 255, 255))

    def to_px(xm: float, zm: float) -> tuple[int, int]:
        px = int(18 + (xm + 60.0) / 860.0 * (IMG_W - 28))
        py = int(IMG_H - 22 - (zm / 145.0) * (IMG_H - 46))
        return px, py

    # Floor
    sd.line([to_px(-50, 0), to_px(780, 0)], fill=(120, 125, 135), width=2)
    # Wall height reference line Z=50mm
    sd.line([to_px(40, 50), to_px(780, 50)], fill=(170, 60, 60), width=1)
    # M5Stack CoreS3 box X=[24.8, 41.4], Z=[11.5, 65.5]
    p0 = to_px(24.8, 65.5)
    p1 = to_px(41.4, 11.5)
    sd.rectangle([p0[0], p0[1], p1[0], p1[1]], outline=(220, 220, 230), fill=(110, 115, 125))
    # Sensor board X=[14.5, 39.5], Z=[2.7, 10.7]
    s0 = to_px(14.5, 10.7)
    s1 = to_px(39.5, 2.7)
    sd.rectangle([s0[0], s0[1], s1[0], s1[1]], fill=(40, 140, 80))
    # Lowered arm keep-out envelope X=[55, 105], Z=[10, 45]
    a0 = to_px(55, 45)
    a1 = to_px(105, 10)
    sd.rectangle([a0[0], a0[1], a1[0], a1[1]], outline=(245, 120, 40), width=1)

    # Balls at 150 mm and 720 mm (r=35mm -> Z=[0, 70])
    for bx_mm in (150.0, 720.0):
        bl = to_px(bx_mm - 35.0, 70.0)
        br = to_px(bx_mm + 35.0, 0.0)
        sd.ellipse([bl[0], bl[1], br[0], br[1]], outline=(250, 214, 20), fill=(180, 150, 15))

    # FOV rays (nominal & +/- 2 deg)
    rays = compute_fov_rays_mm(x_mm, z_mm, th)
    half_vfov = VFOV_DEG / 2.0
    for d_th, col in ((0.0, (0, 240, 255)), (-2.0, (120, 180, 255)), (2.0, (120, 180, 255))):
        w = 2 if d_th == 0.0 else 1
        ang_top = math.radians(th + d_th - half_vfov)
        ang_bot = math.radians(th + d_th + half_vfov)
        z_top_780 = z_mm - (780.0 - x_mm) * math.tan(ang_top)
        x_bot_0 = x_mm + z_mm / math.tan(ang_bot)
        sd.line([to_px(x_mm, z_mm), to_px(780.0, z_top_780)], fill=col, width=w)
        sd.line([to_px(x_mm, z_mm), to_px(x_bot_0, 0.0)], fill=col, width=w)
    # Optical axis
    z_ctr_end = z_mm - (780.0 - x_mm) * math.tan(math.radians(th))
    x_ctr_end = 780.0 if z_ctr_end >= 0 else x_mm + z_mm / math.tan(math.radians(th))
    sd.line([to_px(x_mm, z_mm), to_px(x_ctr_end, max(0.0, z_ctr_end))], fill=(255, 255, 100), width=1)
    sd.text((6, IMG_H - 16), f"Floor near={rays['x_floor_near_mm']}mm | Z=50 wall red | +/-2deg blue", fill=(180, 210, 235))

    canvas.paste(sch, (pad + 2 * (IMG_W + pad), header_h + pad + IMG_H + pad))
    canvas.save(out_path)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    straight_scene = make_scene("straight", include_arm="none")
    t_scene = make_scene("tjunction", include_arm="none")

    records: list[dict[str, Any]] = []
    for z_mm in Z_CAM_MM_LIST:
        for pitch_deg in PITCH_DEG_LIST:
            nom = evaluate_configuration(straight_scene, t_scene, PRIMARY_X_CAM_MM, z_mm, pitch_deg)
            tol_minus = evaluate_configuration(straight_scene, t_scene, PRIMARY_X_CAM_MM, z_mm, pitch_deg - PITCH_TOL_DEG)
            tol_plus = evaluate_configuration(straight_scene, t_scene, PRIMARY_X_CAM_MM, z_mm, pitch_deg + PITCH_TOL_DEG)

            pass_nom, reasons_nom = check_pass(nom)
            pass_minus, reasons_minus = check_pass(tol_minus)
            pass_plus, reasons_plus = check_pass(tol_plus)
            pass_all_tol = pass_nom and pass_minus and pass_plus

            fov_rays = compute_fov_rays_mm(PRIMARY_X_CAM_MM, z_mm, pitch_deg)

            # Balanced engineering score (only meaningful for passing candidates)
            # Higher wall edge coverage + shorter d_min_both + higher b150/far visibility + lower CG (smaller Z)
            score = 0.0
            if pass_nom:
                score = (
                    (30.0 if pass_all_tol else 0.0)
                    + (220.0 - min(220.0, nom["d_min_wall_both_mm"])) * 0.25
                    + nom["scene_b"]["b_150"]["vis_ratio"] * 25.0
                    + nom["scene_a_far"]["vis_ratio"] * 20.0
                    + min(nom["scene_d_perturb"]["worst_wall_edge_px"], 200) * 0.1
                    + (95.0 - z_mm) * 0.35
                )

            nom["pass_nom"] = pass_nom
            nom["reasons_nom"] = reasons_nom
            nom["pass_tol_minus2"] = pass_minus
            nom["reasons_tol_minus2"] = reasons_minus
            nom["pass_tol_plus2"] = pass_plus
            nom["reasons_tol_plus2"] = reasons_plus
            nom["pass_all_tol"] = pass_all_tol
            nom["fov_rays"] = fov_rays
            nom["score"] = round(score, 2)
            records.append(nom)

    # Recessed sensitivity check at X_cam = 32 mm on Z in [70, 80, 90], pitch in [18, 20, 22]
    recessed_checks: list[dict[str, Any]] = []
    for z_mm in (70.0, 80.0, 90.0):
        for pitch_deg in (18.0, 20.0, 22.0):
            rec = evaluate_configuration(straight_scene, t_scene, RECESSED_X_CAM_MM, z_mm, pitch_deg)
            p_ok, p_reasons = check_pass(rec)
            rec["pass_nom"] = p_ok
            rec["reasons_nom"] = p_reasons
            recessed_checks.append(rec)

    passing = sorted(
        [r for r in records if r["pass_nom"]],
        key=lambda x: (x["pass_all_tol"], x["score"]),
        reverse=True,
    )

    if len(passing) == 0:
        raise RuntimeError("No candidate passed hard requirements! Check thresholds or sweep range.")

    top3 = passing[:3]
    recommended = top3[0]
    arm_occl = evaluate_arm_occlusion(
        recommended["x_cam_mm"], recommended["z_cam_mm"], recommended["pitch_deg"]
    )

    # Render contact sheets
    top3_png = OUT_DIR / "top3_scenes_comparison.png"
    tol_png = OUT_DIR / "tolerance_and_occlusion_check.png"
    build_top3_contact_sheet(top3, straight_scene, t_scene, top3_png)
    build_tolerance_and_occlusion_sheet(recommended, straight_scene, tol_png)

    # Save JSON and Markdown table
    payload = {
        "optical_params": {
            "img_w": IMG_W,
            "img_h": IMG_H,
            "dfov_deg": DFOV_DEG,
            "vfov_deg": round(VFOV_DEG, 3),
            "hfov_deg": round(HFOV_DEG, 3),
            "x_cam_primary_mm": PRIMARY_X_CAM_MM,
        },
        "recommended": recommended,
        "recommended_arm_occlusion": arm_occl,
        "top3": top3,
        "all_grid": records,
        "recessed_x32_sensitivity": recessed_checks,
    }
    json_path = OUT_DIR / "sweep_results.json"
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False))

    lines = [
        "| Z [mm] | Pitch [deg] | 720mm Ball (px / topClip) | 150mm Vis | 190mm Vis | BothWall d_min [mm] | T-Junc Posts | Perturb WorstPx | Chassis Occl | +/-2deg Tol | Score | Status |",
        "| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]
    for r in records:
        far = r["scene_a_far"]
        b150 = r["scene_b"]["b_150"]["vis_ratio"]
        b190 = r["scene_b"]["b_190"]["vis_ratio"]
        posts = "OK" if (r["scene_c_t"]["near_posts_ok"] and r["scene_c_t"]["far_posts_ok"]) else ("FarOK" if r["scene_c_t"]["far_posts_ok"] else "NG")
        tol_str = "PASS" if r["pass_all_tol"] else ("NomOnly" if r["pass_nom"] else "FAIL")
        status = "PASS" if r["pass_all_tol"] else ("PASS(tolNG)" if r["pass_nom"] else ", ".join(r["reasons_nom"][:2]))
        lines.append(
            f"| {int(r['z_cam_mm'])} | {int(r['pitch_deg'])} | {far['w_px']}x{far['h_px']} / {far['top_clipped']} | {b150*100:.0f}% | {b190*100:.0f}% | {r['d_min_wall_both_mm']:.0f} | {posts} | {r['scene_d_perturb']['worst_wall_edge_px']} | {r['chassis_occl_pct']:.1f}% | {tol_str} | {r['score']:.1f} | {status} |"
        )
    md_path = OUT_DIR / "summary_table.md"
    md_path.write_text("\n".join(lines) + "\n")

    print(f"Evaluated {len(records)} grid points (+{len(recessed_checks)} recessed checks). Passing nominal: {len(passing)}, Passing +/-2deg tol: {sum(1 for r in passing if r['pass_all_tol'])}")
    print(f"Recommended: Z={recommended['z_cam_mm']} mm, Pitch={recommended['pitch_deg']} deg, X={recommended['x_cam_mm']} mm, Score={recommended['score']}")
    print("Arm occlusion for recommended:", json.dumps(arm_occl))
    print("Keep-out FOV rays:", json.dumps(recommended["fov_rays"]))
    print(f"Outputs written to {OUT_DIR}")


if __name__ == "__main__":
    main()
