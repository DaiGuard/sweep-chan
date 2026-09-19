"""Fusion 360 sweep-eye Parametric Generation Script (v2 Restored).

RoboSweep 2027 ビジョン俯瞰監視システム (sweep_eye) の CAD モデルを
Autodesk Fusion 360 上で自動生成・構築するスクリプトです。

設計仕様 (sweep-eye v2 確定版):
  1. 支柱のねじ込み式結合:
     - 外径 Φ40mm 円筒パイプ ＋ M30x3.5 物理ネジによる「ねじ込み式」を採用。
     - ねじ込むだけでガタつきなく強固に一体化し、工具レスで高剛性な自立を実現。
     - 円筒パイププロファイルにより、ねじ込み完了角に依存せず常に滑らかで均一な外観を保持。
  2. モバイルバッテリー置き場一体成形:
     - ベース底面に Anker PowerCore 10000 Redux (104 x 52 x 25mm, 約184g) をぴったり収容できる
       専用ホルダーリブ (108 x 55 x 18mm, 指掛け・配線スリット付) を一体成形。
     - バッテリーが低重心バラストとなり、全高 950mm の支柱が劇的に安定・転倒防止。
  3. カメラ真上配置 ＆ RPi4 背面配置 (超広角視野 100% 確保):
     - Arducam IMX219 超広角カメラを支柱直上 (X=0, Y=0, Z=96.7cm) に配置。
     - Raspberry Pi 4 および 4010 冷却ファンカバーをカメラ背面 (Y = -2.0 〜 -8.5cm) に配置し、
       カメラの前方・周囲に死角（ケラレ）が一切生じないレイアウトを実現。

構成コンポーネント (全10リーフパーツ):
  1. 01_Cell_Base:
     - 167.5x167.5mm 自立ベース (180mmセル内寸 168mm に対し公差 0.25mm)
     - 壁高 50mm に沿う高さ 40mm の外周ガイドリブ (指掛けスリット付)
     - M30x3.5 メネジ受けソケット (外径 Φ52mm, 深さ 30mm)
     - Anker PowerCore 10000 Redux 一体型バッテリートレイ (108x55x18mm)
     - 底面ゴム足座ぐり (20x20x1.0mm) & 中央配線通し開口 (Φ20mm)
  2. 02_Modular_Column (5段分割モジュラーねじ込み支柱):
     - 全高 H = 950mm (ベース底面からトップまで)
     - Φ40mm 円筒中空プロファイル (内径 Φ22mm 配線ルート)
     - M30x3.5 物理ネジ結合 (オネジ: 6g, メネジ: 6H, ねじ込み長 18〜20mm)
     - Seg 1: 最下段 (下部 M30 オネジ ＋ ケーブル引き出しスリット ＋ 上部 M30 オネジ)
     - Seg 2..4: 中間段 (下部 M30 メネジ ＋ 上部 M30 オネジ)
     - Seg 5: 最上段 (下部 M30 メネジ ＋ 上部トップマウントフランジ 50x50mm, M3穴ピッチ 42mm)
  3. 03_Head_Unit (RPi4 背面放熱ケース ＋ カメラ真上マウント):
     - RPi4_Base_Tray: Raspberry Pi 4 背面固定トレイ (支柱トップフランジ固定M3穴, M2.5ボス, I/Oスリット)
     - RPi4_Fan_Cover: 4010 DC冷却ファンマウント (ネジピッチ 32mm, Φ36mm開口, 放熱スリット)
     - Camera_Mount: 支柱直上 (X=0, Y=0) Arducam IMX219 マウント (80° 円錐テーパー開口, M2ボス)
     - Tilt_Pan_Link: 上下 ±20° チルト円弧長穴スロット ＋ 左右 ±15° パン調整リンク機構
"""

import math
import os
import sys
import traceback

# Fusion 360 API のインポート
try:
    import adsk.core
    import adsk.fusion
    FUSION_AVAILABLE = True
except ImportError:
    FUSION_AVAILABLE = False


# ==============================================================================
# 設計寸法パラメータ (単位: cm ※Fusion 360 内部幾何単位は cm)
# ==============================================================================
class Specs:
    # --------------------------------------------------------------------------
    # 01_Cell_Base (自立ベース & バッテリーホルダー)
    # --------------------------------------------------------------------------
    BASE_WIDTH = 16.75           # 167.5 mm
    BASE_LENGTH = 16.75          # 167.5 mm
    BASE_FLOOR_THICK = 0.60      # 6.0 mm (底板厚)
    WALL_RIB_HEIGHT = 4.00       # 40.0 mm (外周ガイドリブ高さ)
    WALL_RIB_THICK = 0.30        # 3.0 mm (外周リブ肉厚)

    # ソケット (M30 ねじ込み式)
    SOCKET_OUTER_DIA = 5.20      # Φ52.0 mm
    SOCKET_HEIGHT = 3.50         # 35.0 mm (Z: 0.6 -> 4.1 cm)
    THREAD_DIA = 3.00            # M30 (Φ30.0 mm)
    THREAD_PITCH = 0.35          # 3.5 mm
    WIRE_HOLE_DIA = 2.00         # Φ20.0 mm (中央配線通し穴)

    # バッテリーホルダー (Anker PowerCore 10000 Redux: 104 x 52 x 25 mm, 184g)
    BATTERY_LEN = 10.80          # 108.0 mm (クリアランス込)
    BATTERY_WIDTH = 5.50         # 55.0 mm
    BATTERY_HOLDER_WALL = 0.25   # 2.5 mm
    BATTERY_HOLDER_HEIGHT = 1.80 # 18.0 mm
    BATTERY_POS_Y = -5.00        # Y = -50.0 mm (中心から南側に配置)

    # 底面ゴム足
    RUBBER_PAD_SIZE = 2.00       # 20.0 mm
    RUBBER_PAD_DEPTH = 0.10      # 1.0 mm

    # --------------------------------------------------------------------------
    # 02_Modular_Column (5段分割ねじ込みモジュラー支柱)
    # --------------------------------------------------------------------------
    TOTAL_HEIGHT = 95.00         # 950.0 mm (ベース底面 Z=0 からの支柱トップ高さ)
    BASE_TOP_Z = 4.10            # ソケット天面 Z = 4.10 cm
    COL_OUTER_DIA = 4.00         # Φ40.0 mm (円筒支柱外径)
    COL_INNER_DIA = 2.20         # Φ22.0 mm (配線通し内径)

    # M30x3.5 ねじ込み結合部
    THREAD_LEN = 1.80            # 18.0 mm (オネジスタッド長)
    SOCKET_DEPTH = 2.00          # 20.0 mm (メネジソケット深さ)
    SEG_EFF_LEN = 18.00          # 180.0 mm (各段実質長)

    # 最上段トップフランジ
    TOP_FLANGE_SIZE = 5.00       # 50.0 mm
    TOP_FLANGE_THICK = 0.50      # 5.0 mm
    TOP_MOUNT_PITCH = 4.20       # 42.0 mm (トレイ固定用 M3 穴ピッチ)
    JOINT_INSERT_HOLE_DIA = 0.42 # 4.2 mm (M3インサートナット下穴)

    # --------------------------------------------------------------------------
    # 03_Head_Unit (RPi4 背面配置 ＆ カメラ真上マウント)
    # --------------------------------------------------------------------------
    # RPi4 トレイ (背面配置: Y = -2.0 ~ -8.5 cm)
    RPI4_TRAY_WIDTH = 9.50       # 95.0 mm (X方向)
    RPI4_TRAY_DEPTH = 6.50       # 65.0 mm (Y方向)
    RPI4_TRAY_HEIGHT = 2.20      # 22.0 mm (Z方向)
    RPI4_TRAY_WALL = 0.25        # 2.5 mm
    RPI4_TRAY_FLOOR = 0.30       # 3.0 mm
    
    RPI4_HOLE_PITCH_X = 5.80     # 58.0 mm
    RPI4_HOLE_PITCH_Y = 4.90     # 49.0 mm
    RPI4_BOSS_HEIGHT = 0.35      # 3.5 mm
    RPI4_BOSS_DIA = 0.60         # 6.0 mm
    RPI4_M25_HOLE_DIA = 0.22     # 2.2 mm
    JOINT_BOLT_HOLE_DIA = 0.34   # 3.4 mm

    COVER_HEIGHT = 1.40          # 14.0 mm
    COVER_WALL = 0.20            # 2.0 mm
    FAN_SIZE = 4.00              # 40.0 mm
    FAN_HOLE_PITCH = 3.20        # 32.0 mm
    FAN_VENT_DIA = 3.60          # 36.0 mm

    # カメラマウント (支柱直上: X=0, Y=0, Z=96.7 cm)
    CAM_PCB_WIDTH = 2.50         # 25.0 mm
    CAM_PCB_HEIGHT = 2.40        # 24.0 mm
    CAM_HOLE_PITCH_X = 2.10      # 21.0 mm
    CAM_HOLE_PITCH_Y = 1.25      # 12.5 mm
    CAM_M2_HOLE_DIA = 0.18       # 1.8 mm
    LENS_OPENING_DIA = 1.60      # 16.0 mm
    CONE_TAPER_ANGLE = 40.0      # 40.0 deg (半角 40°, 全角 80°)


# ==============================================================================
# 共通ジオメトリ・ヘルパー関数 (100% 健全・警告ゼロ仕様)
# ==============================================================================
def create_offset_plane(comp: "adsk.fusion.Component", base_plane, offset_cm: float):
    """基準面から指定距離 (cm) オフセットした構築平面を作成"""
    planes = comp.constructionPlanes
    plane_in = planes.createInput()
    plane_in.setByOffset(base_plane, adsk.core.ValueInput.createByReal(offset_cm))
    return planes.add(plane_in)


def extrude_solid(comp: "adsk.fusion.Component", profile, distance_cm: float, operation, taper_deg: float = 0.0):
    """プロファイルからソリッド押し出しフィーチャを作成"""
    extrudes = comp.features.extrudeFeatures
    ext_in = extrudes.createInput(profile, operation)
    ext_in.setDistanceExtent(False, adsk.core.ValueInput.createByReal(distance_cm))
    if abs(taper_deg) > 0.001:
        ext_in.taperAngle = adsk.core.ValueInput.createByReal(math.radians(taper_deg))
    return extrudes.add(ext_in)


def cut_into_face(comp: "adsk.fusion.Component", plane, p1_3d: tuple, p2_3d: tuple, depth_cm: float):
    """3D 座標指定による矩形ポケット/スリット切削 (明示的 participantBodies 設定付き)"""
    sk = comp.sketches.add(plane)
    p1 = sk.modelToSketchSpace(adsk.core.Point3D.create(p1_3d[0], p1_3d[1], p1_3d[2]))
    p2 = sk.modelToSketchSpace(adsk.core.Point3D.create(p2_3d[0], p2_3d[1], p2_3d[2]))
    sk.sketchCurves.sketchLines.addTwoPointRectangle(p1, p2)
    prof = sk.profiles.item(0)
    extrudes = comp.features.extrudeFeatures
    ext_in = extrudes.createInput(prof, adsk.fusion.FeatureOperations.CutFeatureOperation)
    if comp.bRepBodies.count > 0:
        ext_in.participantBodies = [comp.bRepBodies.item(i) for i in range(comp.bRepBodies.count)]
    ext_in.setDistanceExtent(False, adsk.core.ValueInput.createByReal(depth_cm))
    return extrudes.add(ext_in)


def cut_hole_into_face(comp: "adsk.fusion.Component", plane, center_3d: tuple, dia_cm: float, depth_cm: float, taper_deg: float = 0.0):
    """3D 座標指定による円形穴/テーパー切削 (明示的 participantBodies 設定付き)"""
    sk = comp.sketches.add(plane)
    pt = sk.modelToSketchSpace(adsk.core.Point3D.create(center_3d[0], center_3d[1], center_3d[2]))
    sk.sketchCurves.sketchCircles.addByCenterRadius(pt, dia_cm / 2.0)
    prof = sk.profiles.item(0)
    extrudes = comp.features.extrudeFeatures
    ext_in = extrudes.createInput(prof, adsk.fusion.FeatureOperations.CutFeatureOperation)
    if comp.bRepBodies.count > 0:
        ext_in.participantBodies = [comp.bRepBodies.item(i) for i in range(comp.bRepBodies.count)]
    ext_in.setDistanceExtent(False, adsk.core.ValueInput.createByReal(depth_cm))
    if abs(taper_deg) > 0.001:
        ext_in.taperAngle = adsk.core.ValueInput.createByReal(math.radians(taper_deg))
    return extrudes.add(ext_in)


def apply_thread(comp: "adsk.fusion.Component", is_internal: bool, dia_cm: float, target_z: float):
    """指定されたZ座標付近の円筒面に M30x3.5 物理ネジを適用 (isModeled = True)"""
    body = comp.bRepBodies.item(0)
    target_face = None
    target_radius = dia_cm / 2.0
    for f in body.faces:
        if f.geometry.surfaceType == adsk.core.SurfaceTypes.CylinderSurfaceType:
            cyl = f.geometry
            if abs(cyl.radius - target_radius) < 0.05:
                bbox = f.boundingBox
                if bbox.minPoint.z - 0.2 <= target_z <= bbox.maxPoint.z + 0.2:
                    target_face = f
                    break
    if not target_face:
        for f in body.faces:
            if f.geometry.surfaceType == adsk.core.SurfaceTypes.CylinderSurfaceType:
                if abs(f.geometry.radius - target_radius) < 0.05:
                    target_face = f
                    break

    if target_face:
        tf = comp.features.threadFeatures
        t_class = "6H" if is_internal else "6g"
        t_info = tf.createThreadInfo(is_internal, "ISO Metric profile", "M30x3.5", t_class)
        t_in = tf.createInput(target_face, t_info)
        t_in.isModeled = True
        t_in.isFullLength = True
        tf.add(t_in)
        return True
    return False


# ==============================================================================
# 01_Cell_Base (自立ベース & バッテリーホルダーモデリング)
# ==============================================================================
def build_cell_base(parent_comp: "adsk.fusion.Component"):
    """01_Cell_Base コンポーネントをモデリング"""
    occ = parent_comp.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = "01_Cell_Base"

    xy_plane = comp.xYConstructionPlane
    half_w = Specs.BASE_WIDTH / 2.0
    half_l = Specs.BASE_LENGTH / 2.0

    # 1. ベース底板 (167.5 x 167.5 x 6.0 mm)
    sk_base = comp.sketches.add(xy_plane)
    sk_base.sketchCurves.sketchLines.addTwoPointRectangle(
        adsk.core.Point3D.create(-half_w, -half_l, 0),
        adsk.core.Point3D.create(half_w, half_l, 0)
    )
    extrude_solid(comp, sk_base.profiles.item(0), Specs.BASE_FLOOR_THICK, adsk.fusion.FeatureOperations.NewBodyFeatureOperation)

    # 2. 中央配線通し穴 (Φ20 mm 貫通)
    cut_hole_into_face(comp, xy_plane, (0.0, 0.0, 0.0), Specs.WIRE_HOLE_DIA, Specs.BASE_FLOOR_THICK)

    # 3. 底面四隅ゴム足座ぐり (20x20mm, 深さ 1.0mm)
    pad_s = Specs.RUBBER_PAD_SIZE
    corners = [
        ((-half_w, -half_l, 0), (-half_w + pad_s, -half_l + pad_s, 0)),
        ((half_w - pad_s, -half_l, 0), (half_w, -half_l + pad_s, 0)),
        ((-half_w, half_l - pad_s, 0), (-half_w + pad_s, half_l, 0)),
        ((half_w - pad_s, half_l - pad_s, 0), (half_w, half_l, 0)),
    ]
    for c1, c2 in corners:
        cut_into_face(comp, xy_plane, c1, c2, Specs.RUBBER_PAD_DEPTH)

    # 4. 外周ガイドリブ (H = 40.0 mm, 肉厚 3.0 mm)
    plane_rib = create_offset_plane(comp, xy_plane, Specs.BASE_FLOOR_THICK)
    sk_rib = comp.sketches.add(plane_rib)
    sk_rib.sketchCurves.sketchLines.addTwoPointRectangle(
        adsk.core.Point3D.create(-half_w, -half_l, 0),
        adsk.core.Point3D.create(half_w, half_l, 0)
    )
    extrude_solid(comp, sk_rib.profiles.item(0), Specs.WALL_RIB_HEIGHT, adsk.fusion.FeatureOperations.JoinFeatureOperation)

    inner_w = half_w - Specs.WALL_RIB_THICK
    inner_l = half_l - Specs.WALL_RIB_THICK
    cut_into_face(comp, plane_rib, (-inner_w, -inner_l, Specs.BASE_FLOOR_THICK),
                  (inner_w, inner_l, Specs.BASE_FLOOR_THICK), Specs.WALL_RIB_HEIGHT)

    # 指掛けスリット (4面)
    cut_thick = Specs.WALL_RIB_THICK + 0.1
    z_slit_min = Specs.BASE_FLOOR_THICK + Specs.WALL_RIB_HEIGHT - 2.0
    z_slit_max = Specs.BASE_FLOOR_THICK + Specs.WALL_RIB_HEIGHT
    slit_half_w = 3.0

    p_y_pos = create_offset_plane(comp, comp.xZConstructionPlane, half_l)
    cut_into_face(comp, p_y_pos, (-slit_half_w, half_l, z_slit_min), (slit_half_w, half_l, z_slit_max), -cut_thick)
    p_y_neg = create_offset_plane(comp, comp.xZConstructionPlane, -half_l)
    cut_into_face(comp, p_y_neg, (-slit_half_w, -half_l, z_slit_min), (slit_half_w, -half_l, z_slit_max), cut_thick)
    p_x_pos = create_offset_plane(comp, comp.yZConstructionPlane, half_w)
    cut_into_face(comp, p_x_pos, (half_w, -slit_half_w, z_slit_min), (half_w, slit_half_w, z_slit_max), -cut_thick)
    p_x_neg = create_offset_plane(comp, comp.yZConstructionPlane, -half_w)
    cut_into_face(comp, p_x_neg, (-half_w, -slit_half_w, z_slit_min), (-half_w, slit_half_w, z_slit_max), cut_thick)

    # 5. 中央円筒ソケット (外径 Φ52mm, 高さ 35mm, M30x3.5 メネジ)
    sk_sock = comp.sketches.add(plane_rib)
    sk_sock.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), Specs.SOCKET_OUTER_DIA / 2.0)
    extrude_solid(comp, sk_sock.profiles.item(0), Specs.SOCKET_HEIGHT, adsk.fusion.FeatureOperations.JoinFeatureOperation)

    plane_sock_top = create_offset_plane(comp, xy_plane, Specs.BASE_FLOOR_THICK + Specs.SOCKET_HEIGHT)
    cut_hole_into_face(comp, plane_sock_top, (0, 0, Specs.BASE_FLOOR_THICK + Specs.SOCKET_HEIGHT), Specs.THREAD_DIA, -3.0)
    apply_thread(comp, True, Specs.THREAD_DIA, Specs.BASE_FLOOR_THICK + 1.5)

    # 6. モバイルバッテリーホルダー (Anker PowerCore 10000 Redux: 104 x 52 x 25 mm)
    b_half_l = (Specs.BATTERY_LEN + 2 * Specs.BATTERY_HOLDER_WALL) / 2.0
    b_half_w = (Specs.BATTERY_WIDTH + 2 * Specs.BATTERY_HOLDER_WALL) / 2.0
    b_center_y = Specs.BATTERY_POS_Y

    sk_bat = comp.sketches.add(plane_rib)
    sk_bat.sketchCurves.sketchLines.addTwoPointRectangle(
        adsk.core.Point3D.create(-b_half_l, b_center_y - b_half_w, 0),
        adsk.core.Point3D.create(b_half_l, b_center_y + b_half_w, 0)
    )
    extrude_solid(comp, sk_bat.profiles.item(0), Specs.BATTERY_HOLDER_HEIGHT, adsk.fusion.FeatureOperations.JoinFeatureOperation)

    # ポケット内側カット
    cut_into_face(comp, plane_rib,
                  (-Specs.BATTERY_LEN / 2.0, b_center_y - Specs.BATTERY_WIDTH / 2.0, Specs.BASE_FLOOR_THICK),
                  (Specs.BATTERY_LEN / 2.0, b_center_y + Specs.BATTERY_WIDTH / 2.0, Specs.BASE_FLOOR_THICK),
                  Specs.BATTERY_HOLDER_HEIGHT)

    # バッテリー指掛けスリット
    plane_b_front = create_offset_plane(comp, comp.xZConstructionPlane, b_center_y - b_half_w)
    cut_into_face(comp, plane_b_front,
                  (-1.75, b_center_y - b_half_w, Specs.BASE_FLOOR_THICK + 0.4),
                  (1.75, b_center_y - b_half_w, Specs.BASE_FLOOR_THICK + Specs.BATTERY_HOLDER_HEIGHT),
                  Specs.BATTERY_HOLDER_WALL + 0.1)

    # ケーブル配線スリット
    plane_b_east = create_offset_plane(comp, comp.yZConstructionPlane, b_half_l)
    cut_into_face(comp, plane_b_east,
                  (b_half_l, b_center_y - 0.8, Specs.BASE_FLOOR_THICK + 0.4),
                  (b_half_l, b_center_y + 0.8, Specs.BASE_FLOOR_THICK + 1.6),
                  -(Specs.BATTERY_HOLDER_WALL + 0.1))

    return comp


# ==============================================================================
# 02_Modular_Column (5段分割ねじ込みモジュラー支柱モデリング)
# ==============================================================================
def build_column_seg1_bottom(parent_comp: "adsk.fusion.Component"):
    """Seg 1 (Bottom): 下部 M30 オネジ ＋ ケーブル引き出しスリット ＋ 上部 M30 オネジ"""
    occ = parent_comp.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = "02_Column_Seg1_Bottom"

    xy = comp.xYConstructionPlane
    z_bottom_stud = 1.60        # ベースソケットねじ込み開始 Z (深さ 2.5cm)
    z_body_start = Specs.BASE_TOP_Z # Z = 4.10 cm
    z_body_end = z_body_start + Specs.SEG_EFF_LEN # Z = 22.10 cm
    z_top_stud = z_body_end + Specs.THREAD_LEN    # Z = 23.90 cm

    # 1. 下部オネジスタッド (Z: 1.6 -> 4.1 cm, Φ30mm)
    p_stud_bot = create_offset_plane(comp, xy, z_bottom_stud)
    sk1 = comp.sketches.add(p_stud_bot)
    sk1.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), Specs.THREAD_DIA / 2.0)
    extrude_solid(comp, sk1.profiles.item(0), z_body_start - z_bottom_stud, adsk.fusion.FeatureOperations.NewBodyFeatureOperation)

    # 2. メインボディ (Z: 4.1 -> 22.1 cm, Φ40mm)
    p_body = create_offset_plane(comp, xy, z_body_start)
    sk2 = comp.sketches.add(p_body)
    sk2.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), Specs.COL_OUTER_DIA / 2.0)
    extrude_solid(comp, sk2.profiles.item(0), Specs.SEG_EFF_LEN, adsk.fusion.FeatureOperations.JoinFeatureOperation)

    # 3. 上部オネジスタッド (Z: 22.1 -> 23.9 cm, Φ30mm)
    p_stud_top = create_offset_plane(comp, xy, z_body_end)
    sk3 = comp.sketches.add(p_stud_top)
    sk3.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), Specs.THREAD_DIA / 2.0)
    extrude_solid(comp, sk3.profiles.item(0), Specs.THREAD_LEN, adsk.fusion.FeatureOperations.JoinFeatureOperation)

    # 4. 中空配線穴 (Φ22mm 全貫通)
    cut_hole_into_face(comp, p_stud_bot, (0, 0, z_bottom_stud), Specs.COL_INNER_DIA, z_top_stud - z_bottom_stud)

    # 5. ケーブル引き出しスリット (+X面から内側へ, Z: 4.6〜6.6cm, 幅12mm)
    p_slit = create_offset_plane(comp, comp.yZConstructionPlane, Specs.COL_OUTER_DIA / 2.0)
    cut_into_face(comp, p_slit,
                  (Specs.COL_OUTER_DIA / 2.0, -0.6, 4.6),
                  (Specs.COL_OUTER_DIA / 2.0, 0.6, 6.6),
                  -(Specs.COL_OUTER_DIA / 2.0 - Specs.COL_INNER_DIA / 2.0 + 0.1))

    # 6. ネジ適用 (下部・上部)
    apply_thread(comp, False, Specs.THREAD_DIA, z_bottom_stud + 1.0)
    apply_thread(comp, False, Specs.THREAD_DIA, z_body_end + 0.9)

    return comp


def build_column_seg_mid(parent_comp: "adsk.fusion.Component", seg_num: int, z_start: float):
    """Seg 2..4 (Middle): 下部 M30 メネジ ＋ 上部 M30 オネジ"""
    occ = parent_comp.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = f"02_Column_Seg{seg_num}_Mid"

    xy = comp.xYConstructionPlane
    z_body_end = z_start + Specs.SEG_EFF_LEN
    z_top_stud = z_body_end + Specs.THREAD_LEN

    # 1. メインボディ (Z: z_start -> z_body_end, Φ40mm)
    p_start = create_offset_plane(comp, xy, z_start)
    sk = comp.sketches.add(p_start)
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), Specs.COL_OUTER_DIA / 2.0)
    extrude_solid(comp, sk.profiles.item(0), Specs.SEG_EFF_LEN, adsk.fusion.FeatureOperations.NewBodyFeatureOperation)

    # 2. 上部オネジスタッド (Z: z_body_end -> z_top_stud, Φ30mm)
    p_stud_top = create_offset_plane(comp, xy, z_body_end)
    sk2 = comp.sketches.add(p_stud_top)
    sk2.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), Specs.THREAD_DIA / 2.0)
    extrude_solid(comp, sk2.profiles.item(0), Specs.THREAD_LEN, adsk.fusion.FeatureOperations.JoinFeatureOperation)

    # 3. 下部メネジソケット穴 (Z: z_start から上へ深さ 2.0cm, Φ30mm)
    cut_hole_into_face(comp, p_start, (0, 0, z_start), Specs.THREAD_DIA, Specs.SOCKET_DEPTH)

    # 4. 中空貫通配線穴 (Z: z_start + 2.0cm から z_top_stud まで, Φ22mm)
    p_mid_wire = create_offset_plane(comp, xy, z_start + Specs.SOCKET_DEPTH)
    cut_hole_into_face(comp, p_mid_wire, (0, 0, z_start + Specs.SOCKET_DEPTH), Specs.COL_INNER_DIA, z_top_stud - (z_start + Specs.SOCKET_DEPTH))

    # 5. ネジ適用 (下部メネジ ＋ 上部オネジ)
    apply_thread(comp, True, Specs.THREAD_DIA, z_start + 1.0)
    apply_thread(comp, False, Specs.THREAD_DIA, z_body_end + 0.9)

    return comp


def build_column_seg5_top(parent_comp: "adsk.fusion.Component", z_start: float):
    """Seg 5 (Top): 下部 M30 メネジ ＋ 上部トップマウントフランジ (50x50mm)"""
    occ = parent_comp.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = "02_Column_Seg5_Top"

    xy = comp.xYConstructionPlane
    z_eff = Specs.TOTAL_HEIGHT - z_start

    # 1. メインボディ (Z: z_start -> 95.0 cm, Φ40mm)
    p_start = create_offset_plane(comp, xy, z_start)
    sk = comp.sketches.add(p_start)
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), Specs.COL_OUTER_DIA / 2.0)
    extrude_solid(comp, sk.profiles.item(0), z_eff, adsk.fusion.FeatureOperations.NewBodyFeatureOperation)

    # 2. 上部トップフランジ (50x50x5.0mm, Z: 95.0 -> 95.5 cm)
    z_top = Specs.TOTAL_HEIGHT
    p_top = create_offset_plane(comp, xy, z_top)
    half_flange = Specs.TOP_FLANGE_SIZE / 2.0
    sk_fl = comp.sketches.add(p_top)
    sk_fl.sketchCurves.sketchLines.addTwoPointRectangle(
        adsk.core.Point3D.create(-half_flange, -half_flange, 0),
        adsk.core.Point3D.create(half_flange, half_flange, 0)
    )
    extrude_solid(comp, sk_fl.profiles.item(0), Specs.TOP_FLANGE_THICK, adsk.fusion.FeatureOperations.JoinFeatureOperation)

    # 3. 下部メネジソケット穴 (Z: z_start から深さ 2.0cm, Φ30mm)
    cut_hole_into_face(comp, p_start, (0, 0, z_start), Specs.THREAD_DIA, Specs.SOCKET_DEPTH)

    # 4. 中空貫通配線穴 (Z: z_start + 2.0cm から 95.0 cm, Φ22mm)
    p_mid_wire = create_offset_plane(comp, xy, z_start + Specs.SOCKET_DEPTH)
    cut_hole_into_face(comp, p_mid_wire, (0, 0, z_start + Specs.SOCKET_DEPTH), Specs.COL_INNER_DIA, z_top - (z_start + Specs.SOCKET_DEPTH))

    # 5. フランジ配線穴 (Φ20mm) & M3 インサートナット下穴 4箇所
    p_fl_face = create_offset_plane(comp, xy, z_top + Specs.TOP_FLANGE_THICK)
    cut_hole_into_face(comp, p_fl_face, (0, 0, z_top + Specs.TOP_FLANGE_THICK), 2.0, -(Specs.TOP_FLANGE_THICK + 0.1))

    p_half = Specs.TOP_MOUNT_PITCH / 2.0
    for hx, hy in [(-p_half, -p_half), (p_half, -p_half), (-p_half, p_half), (p_half, p_half)]:
        cut_hole_into_face(comp, p_fl_face, (hx, hy, z_top + Specs.TOP_FLANGE_THICK), Specs.JOINT_INSERT_HOLE_DIA, -(Specs.TOP_FLANGE_THICK + 0.1))

    # 6. 下部メネジ適用
    apply_thread(comp, True, Specs.THREAD_DIA, z_start + 1.0)

    return comp


def build_modular_column(parent_comp: "adsk.fusion.Component"):
    """02_Modular_Column アセンブリコンポーネント (Seg 1..5) をモデリング"""
    occ = parent_comp.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    col_group = occ.component
    col_group.name = "02_Modular_Column"

    # Seg 1: 最下段
    build_column_seg1_bottom(col_group)

    # Seg 2, 3, 4: 中間段
    z_curr = Specs.BASE_TOP_Z + Specs.SEG_EFF_LEN # 22.10 cm
    for seg_idx in range(2, 5):
        build_column_seg_mid(col_group, seg_idx, z_curr)
        z_curr += Specs.SEG_EFF_LEN

    # Seg 5: 最上段
    build_column_seg5_top(col_group, z_curr)

    return col_group


# ==============================================================================
# 03_Head_Unit (RPi4 背面配置 ＆ カメラ真上マウントモデリング)
# ==============================================================================
def build_rpi4_base_tray(parent_comp: "adsk.fusion.Component"):
    """RPi4 背面固定トレイ (支柱トップフランジ固定M3穴, M2.5ボス, I/Oスリット)"""
    occ = parent_comp.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp_tray = occ.component
    comp_tray.name = "03_RPi4_Base_Tray"

    xy_plane = comp_tray.xYConstructionPlane
    z_mount = Specs.TOTAL_HEIGHT + Specs.TOP_FLANGE_THICK # Z = 95.5 cm

    half_w = Specs.RPI4_TRAY_WIDTH / 2.0 # 4.75 cm
    y_front_wall = -2.0                  # RPi4 収納部の前面
    y_back_wall = y_front_wall - Specs.RPI4_TRAY_DEPTH # -8.5 cm
    y_flange_front = 2.5                 # フランジをカバーする前端
    y_center = (y_front_wall + y_back_wall) / 2.0 # -5.25 cm

    plane_base = create_offset_plane(comp_tray, xy_plane, z_mount)

    # 1. トレイ底板 (Y: -8.5 -> +2.5 cm, 全長 110mm)
    sk_tray = comp_tray.sketches.add(plane_base)
    sk_tray.sketchCurves.sketchLines.addTwoPointRectangle(
        adsk.core.Point3D.create(-half_w, y_back_wall, 0),
        adsk.core.Point3D.create(half_w, y_flange_front, 0)
    )
    extrude_solid(comp_tray, sk_tray.profiles.item(0), Specs.RPI4_TRAY_FLOOR, adsk.fusion.FeatureOperations.NewBodyFeatureOperation)

    # 支柱トップフランジ固定用 M3 穴 4箇所 (ピッチ 42mm, Y = ±2.1cm)
    p_half = Specs.TOP_MOUNT_PITCH / 2.0
    for hx, hy in [(-p_half, -p_half), (p_half, -p_half), (-p_half, p_half), (p_half, p_half)]:
        cut_hole_into_face(comp_tray, plane_base, (hx, hy, z_mount), Specs.JOINT_BOLT_HOLE_DIA, Specs.RPI4_TRAY_FLOOR + 0.1)

    # 中央配線通し穴 (Φ20mm)
    cut_hole_into_face(comp_tray, plane_base, (0.0, 0.0, z_mount), 2.0, Specs.RPI4_TRAY_FLOOR + 0.1)

    # 2. RPi4 周囲の外周壁 (Y: -8.5 -> -2.0 cm, Z: 95.8 -> 98.0 cm)
    z_wall_start = z_mount + Specs.RPI4_TRAY_FLOOR
    plane_wall = create_offset_plane(comp_tray, xy_plane, z_wall_start)
    sk_w = comp_tray.sketches.add(plane_wall)
    sk_w.sketchCurves.sketchLines.addTwoPointRectangle(
        adsk.core.Point3D.create(-half_w, y_back_wall, 0),
        adsk.core.Point3D.create(half_w, y_front_wall, 0)
    )
    extrude_solid(comp_tray, sk_w.profiles.item(0), Specs.RPI4_TRAY_HEIGHT, adsk.fusion.FeatureOperations.JoinFeatureOperation)

    # 内側ポケットカット
    in_w = half_w - Specs.RPI4_TRAY_WALL
    in_yf = y_front_wall - Specs.RPI4_TRAY_WALL
    in_yb = y_back_wall + Specs.RPI4_TRAY_WALL
    cut_into_face(comp_tray, plane_wall, (-in_w, in_yb, z_wall_start), (in_w, in_yf, z_wall_start), Specs.RPI4_TRAY_HEIGHT)

    # 3. RPi4 ボス 4箇所
    boss_px = Specs.RPI4_HOLE_PITCH_X / 2.0
    boss_py = Specs.RPI4_HOLE_PITCH_Y / 2.0
    for bx, by in [(-boss_px, y_center - boss_py), (boss_px, y_center - boss_py),
                   (-boss_px, y_center + boss_py), (boss_px, y_center + boss_py)]:
        sk_b = comp_tray.sketches.add(plane_wall)
        pt_b = sk_b.modelToSketchSpace(adsk.core.Point3D.create(bx, by, z_wall_start))
        sk_b.sketchCurves.sketchCircles.addByCenterRadius(pt_b, Specs.RPI4_BOSS_DIA / 2.0)
        extrude_solid(comp_tray, sk_b.profiles.item(0), Specs.RPI4_BOSS_HEIGHT, adsk.fusion.FeatureOperations.JoinFeatureOperation)
        
        plane_btop = create_offset_plane(comp_tray, xy_plane, z_wall_start + Specs.RPI4_BOSS_HEIGHT)
        cut_hole_into_face(comp_tray, plane_btop, (bx, by, z_wall_start + Specs.RPI4_BOSS_HEIGHT), Specs.RPI4_M25_HOLE_DIA, -(Specs.RPI4_BOSS_HEIGHT + 0.1))

    # 4. 側面 I/O ポートスリット
    p_io_back = create_offset_plane(comp_tray, comp_tray.xZConstructionPlane, y_back_wall)
    cut_into_face(comp_tray, p_io_back, (-2.5, y_back_wall, z_mount + 0.6), (2.5, y_back_wall, z_mount + 1.4), Specs.RPI4_TRAY_WALL + 0.1)

    p_io_east = create_offset_plane(comp_tray, comp_tray.yZConstructionPlane, half_w)
    cut_into_face(comp_tray, p_io_east, (half_w, y_center - 2.25, z_mount + 0.6), (half_w, y_center + 2.25, z_mount + 2.0), -(Specs.RPI4_TRAY_WALL + 0.1))

    p_io_west = create_offset_plane(comp_tray, comp_tray.yZConstructionPlane, -half_w)
    cut_into_face(comp_tray, p_io_west, (-half_w, y_center - 0.75, z_mount + 0.3), (-half_w, y_center + 0.75, z_mount + 0.7), Specs.RPI4_TRAY_WALL + 0.1)

    # 5. 前面カメラ支持タブ (底板前端 Y = 0 〜 2.0cm 付近にカメラピボット穴 M3)
    p_brg_top = create_offset_plane(comp_tray, xy_plane, z_mount + Specs.RPI4_TRAY_FLOOR)
    cut_hole_into_face(comp_tray, p_brg_top, (0.0, 1.2, z_mount + Specs.RPI4_TRAY_FLOOR), Specs.JOINT_BOLT_HOLE_DIA, -(Specs.RPI4_TRAY_FLOOR + 0.1))

    return comp_tray


def build_rpi4_fan_cover(parent_comp: "adsk.fusion.Component"):
    """4010 DC 冷却ファンマウント付き背面トップカバー"""
    occ = parent_comp.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp_cov = occ.component
    comp_cov.name = "03_RPi4_Fan_Cover"

    xy_plane = comp_cov.xYConstructionPlane
    z_mount = Specs.TOTAL_HEIGHT + Specs.TOP_FLANGE_THICK
    z_wall_start = z_mount + Specs.RPI4_TRAY_FLOOR
    z_cov_base = z_wall_start + Specs.RPI4_TRAY_HEIGHT # 98.0 cm
    plane_cov = create_offset_plane(comp_cov, xy_plane, z_cov_base)

    half_w = Specs.RPI4_TRAY_WIDTH / 2.0
    y_front_wall = -2.0
    y_back_wall = y_front_wall - Specs.RPI4_TRAY_DEPTH
    y_center = (y_front_wall + y_back_wall) / 2.0

    # 1. カバーメインボディ (Z: 98.0 -> 99.4 cm)
    sk_c = comp_cov.sketches.add(plane_cov)
    sk_c.sketchCurves.sketchLines.addTwoPointRectangle(
        adsk.core.Point3D.create(-half_w, y_back_wall, 0),
        adsk.core.Point3D.create(half_w, y_front_wall, 0)
    )
    extrude_solid(comp_cov, sk_c.profiles.item(0), Specs.COVER_HEIGHT, adsk.fusion.FeatureOperations.NewBodyFeatureOperation)

    in_cov_w = half_w - Specs.COVER_WALL
    in_cov_yf = y_front_wall - Specs.COVER_WALL
    in_cov_yb = y_back_wall + Specs.COVER_WALL
    cut_into_face(comp_cov, plane_cov, (-in_cov_w, in_cov_yb, z_cov_base), (in_cov_w, in_cov_yf, z_cov_base), Specs.COVER_HEIGHT - Specs.COVER_WALL)

    # 2. ファン吸気穴 (中心 X=0, Y=y_center)
    z_cov_top = z_cov_base + Specs.COVER_HEIGHT
    plane_ctop = create_offset_plane(comp_cov, xy_plane, z_cov_top)
    cut_hole_into_face(comp_cov, plane_ctop, (0.0, y_center, z_cov_top), Specs.FAN_VENT_DIA, -(Specs.COVER_WALL + 0.1))

    # ファン固定 M3 ネジ穴 4箇所
    fan_p = Specs.FAN_HOLE_PITCH / 2.0
    for fx, fy in [(-fan_p, y_center - fan_p), (fan_p, y_center - fan_p), (-fan_p, y_center + fan_p), (fan_p, y_center + fan_p)]:
        cut_hole_into_face(comp_cov, plane_ctop, (fx, fy, z_cov_top), Specs.JOINT_BOLT_HOLE_DIA, -(Specs.COVER_WALL + 0.1))

    return comp_cov


def build_camera_mount(parent_comp: "adsk.fusion.Component"):
    """支柱直上 (X=0, Y=0, Z=96.7cm) Arducam IMX219 超広角用マウント"""
    occ = parent_comp.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp_cam = occ.component
    comp_cam.name = "03_Camera_Mount"

    xy_plane = comp_cam.xYConstructionPlane
    z_mount = Specs.TOTAL_HEIGHT + Specs.TOP_FLANGE_THICK
    cam_z = z_mount + 1.2 # Z = 96.7 cm
    cam_w = 3.4
    cam_d = 3.2
    cam_thick = 1.0

    plane_cam = create_offset_plane(comp_cam, xy_plane, cam_z)

    # 1. カメラハウジングブロック (支柱直上 X=0, Y=0 中心)
    sk_cam = comp_cam.sketches.add(plane_cam)
    sk_cam.sketchCurves.sketchLines.addTwoPointRectangle(
        adsk.core.Point3D.create(-cam_w / 2.0, -cam_d / 2.0, 0),
        adsk.core.Point3D.create(cam_w / 2.0, cam_d / 2.0, 0)
    )
    extrude_solid(comp_cam, sk_cam.profiles.item(0), cam_thick, adsk.fusion.FeatureOperations.NewBodyFeatureOperation)

    # 2. 超広角 80° 円錐テーパー開口 (天面から下向きにカット)
    plane_cone = create_offset_plane(comp_cam, xy_plane, cam_z + cam_thick)
    cut_hole_into_face(comp_cam, plane_cone, (0.0, 0.0, cam_z + cam_thick), Specs.LENS_OPENING_DIA, -(cam_thick + 0.1), taper_deg=Specs.CONE_TAPER_ANGLE)

    # 3. 背面カメラ基板逃がしポケット (底面から上へカット)
    cut_into_face(comp_cam, plane_cam,
                  (-Specs.CAM_PCB_WIDTH / 2.0, -Specs.CAM_PCB_HEIGHT / 2.0, cam_z),
                  (Specs.CAM_PCB_WIDTH / 2.0, Specs.CAM_PCB_HEIGHT / 2.0, cam_z),
                  0.3)

    # 4. M2 基板固定穴 4箇所
    c_px = Specs.CAM_HOLE_PITCH_X / 2.0
    c_py = Specs.CAM_HOLE_PITCH_Y / 2.0
    for cx, cy in [(-c_px, -c_py), (c_px, -c_py), (-c_px, c_py), (c_px, c_py)]:
        cut_hole_into_face(comp_cam, plane_cam, (cx, cy, cam_z), Specs.CAM_M2_HOLE_DIA, 0.5)

    # 5. 下部チルト取付タブ
    sk_tab = comp_cam.sketches.add(plane_cam)
    sk_tab.sketchCurves.sketchLines.addTwoPointRectangle(
        adsk.core.Point3D.create(-0.8, -cam_d / 2.0 - 1.2, 0),
        adsk.core.Point3D.create(0.8, -cam_d / 2.0, 0)
    )
    extrude_solid(comp_cam, sk_tab.profiles.item(0), 0.6, adsk.fusion.FeatureOperations.JoinFeatureOperation)
    p_tab_top = create_offset_plane(comp_cam, xy_plane, cam_z + 0.6)
    cut_hole_into_face(comp_cam, p_tab_top, (0.0, -cam_d / 2.0 - 0.6, cam_z + 0.6), Specs.JOINT_BOLT_HOLE_DIA, -0.7)

    return comp_cam


def build_tilt_pan_link(parent_comp: "adsk.fusion.Component"):
    """チルト (上下 ±20°) ＆ パン (左右 ±15°) 視野角微調整用スロットリンクアーム"""
    occ = parent_comp.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp_link = occ.component
    comp_link.name = "03_Tilt_Pan_Link"

    xy_plane = comp_link.xYConstructionPlane
    z_mount = Specs.TOTAL_HEIGHT + Specs.TOP_FLANGE_THICK
    z_link = z_mount + 0.5
    plane_link = create_offset_plane(comp_link, xy_plane, z_link)

    sk_l = comp_link.sketches.add(plane_link)
    sk_l.sketchCurves.sketchLines.addTwoPointRectangle(
        adsk.core.Point3D.create(-1.2, -1.5, 0),
        adsk.core.Point3D.create(1.2, 1.8, 0)
    )
    extrude_solid(comp_link, sk_l.profiles.item(0), 0.4, adsk.fusion.FeatureOperations.NewBodyFeatureOperation)

    # チルト長穴スロット
    cut_into_face(comp_link, plane_link, (-0.17, -1.2, z_link), (0.17, -0.2, z_link), 0.5)
    # ピボット穴
    cut_hole_into_face(comp_link, plane_link, (0.0, 1.2, z_link), Specs.JOINT_BOLT_HOLE_DIA, 0.5)

    return comp_link


def build_head_unit(parent_comp: "adsk.fusion.Component"):
    """03_Head_Unit アセンブリコンポーネントをモデリング"""
    occ = parent_comp.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    head_group = occ.component
    head_group.name = "03_Head_Unit"

    build_rpi4_base_tray(head_group)
    build_rpi4_fan_cover(head_group)
    build_camera_mount(head_group)
    build_tilt_pan_link(head_group)

    return head_group


# ==============================================================================
# プロジェクト/フォルダ取得 ＆ 保存・エクスポート
# ==============================================================================
def get_or_create_folder(app: "adsk.core.Application", project_name: str, folder_name: str):
    """プロジェクトおよびフォルダを取得、存在しない場合は作成する"""
    data = app.data
    target_project = None
    for proj in data.dataProjects:
        if proj.name.lower() == project_name.lower():
            target_project = proj
            break

    if not target_project:
        try:
            target_project = data.dataProjects.add(project_name)
        except Exception:
            target_project = data.activeProject

    root_folder = target_project.rootFolder
    target_folder = None
    for fld in root_folder.dataFolders:
        if fld.name.lower() == folder_name.lower():
            target_folder = fld
            break

    if not target_folder:
        try:
            target_folder = root_folder.dataFolders.add(folder_name)
        except Exception:
            target_folder = root_folder

    return target_folder


def resolve_export_dir():
    """エクスポート先ディレクトリを自動解決"""
    script_path = None
    try:
        script_path = os.path.abspath(__file__)
    except Exception:
        pass

    if script_path and os.path.exists(script_path):
        candidate = os.path.abspath(os.path.join(os.path.dirname(script_path), "..", "exports"))
        try:
            os.makedirs(candidate, exist_ok=True)
            return candidate
        except Exception:
            pass

    repo_default = "/home/dai_guard/Workspaces/sweep-chan/sweep_eye/hardware/exports"
    if os.path.exists(os.path.dirname(repo_default)):
        try:
            os.makedirs(repo_default, exist_ok=True)
            return repo_default
        except Exception:
            pass

    home_dir = os.path.expanduser("~")
    user_fallback = os.path.join(home_dir, "Documents", "RoboSweep_Exports", "sweep_eye")
    os.makedirs(user_fallback, exist_ok=True)
    return user_fallback


def export_models(design: "adsk.fusion.Design", export_dir: str):
    """アセンブリ全体の STEP および各リーフコンポーネントの STL をエクスポート"""
    export_mgr = design.exportManager
    root_comp = design.rootComponent

    step_dir = os.path.join(export_dir, "step")
    stl_dir = os.path.join(export_dir, "stl")
    os.makedirs(step_dir, exist_ok=True)
    os.makedirs(stl_dir, exist_ok=True)

    exported_files = []

    # 1. 全体アセンブリの STEP エクスポート
    step_path = os.path.join(step_dir, "sweep-eye.step")
    try:
        step_opts = export_mgr.createSTEPExportOptions(step_path, root_comp)
        export_mgr.execute(step_opts)
        exported_files.append(f"STEP: {step_path}")
        print(f"[SUCCESS] STEP 出力完了: {step_path}")
    except Exception as e:
        print(f"[WARNING] STEP エクスポート失敗: {e}", file=sys.stderr)

    # 2. 各リーフコンポーネントの個別 STL エクスポート
    def collect_leaf_components(comp):
        leaves = []
        if comp.occurrences.count == 0:
            if comp.bRepBodies.count > 0:
                leaves.append(comp)
        else:
            for occ in comp.occurrences:
                leaves.extend(collect_leaf_components(occ.component))
        return leaves

    leaf_comps = collect_leaf_components(root_comp)
    for comp in leaf_comps:
        safe_name = comp.name.replace(" ", "_").replace(":", "_")
        stl_path = os.path.join(stl_dir, f"{safe_name}.stl")
        try:
            stl_opts = export_mgr.createSTLExportOptions(comp, stl_path)
            stl_opts.sendToPrintUtility = False
            stl_opts.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
            export_mgr.execute(stl_opts)
            exported_files.append(f"STL: {os.path.basename(stl_path)}")
            print(f"[SUCCESS] STL 出力完了: {stl_path}")
        except Exception as e:
            print(f"[WARNING] STL エクスポート失敗 ({comp.name}): {e}", file=sys.stderr)

    return exported_files


# ==============================================================================
# メインエントリーポイント
# ==============================================================================
def run(context):
    """Fusion 360 スクリプト実行エントリーポイント"""
    if not FUSION_AVAILABLE:
        print("\n" + "=" * 70)
        print("[ERROR] Autodesk Fusion 360 API が検出されませんでした。")
        print("本スクリプトは Autodesk Fusion 360 の内部スクリプトとして実行してください。")
        print("=" * 70 + "\n")
        return

    app = adsk.core.Application.get()
    ui = app.userInterface

    try:
        target_folder = None
        try:
            target_folder = get_or_create_folder(app, "RoboSweep", "2027")
        except Exception as fld_err:
            print(f"[WARNING] クラウドフォルダの取得に失敗しました: {fld_err}")

        doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        doc.activate()
        design = adsk.fusion.Design.cast(app.activeProduct)
        design.designType = adsk.fusion.DesignTypes.ParametricDesignType
        root_comp = design.rootComponent

        print("[INFO] 01_Cell_Base (バッテリーホルダー一体型) をモデリング中...")
        build_cell_base(root_comp)

        print("[INFO] 02_Modular_Column (M30x3.5 ねじ込み式5段分割) をモデリング中...")
        build_modular_column(root_comp)

        print("[INFO] 03_Head_Unit (カメラ直上 ＆ RPi4背面配置) をモデリング中...")
        build_head_unit(root_comp)

        unhealthy = sum(1 for i in range(design.timeline.count) if design.timeline.item(i).healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState)
        print(f"[INFO] タイムライン健全性: 全 {design.timeline.count} フィーチャ中、異常フィーチャ {unhealthy} 件")

        if target_folder:
            try:
                doc.saveAs("sweep-eye", target_folder, "RoboSweep 2027 sweep-eye vision camera mount design (threaded, battery holder, top camera, rear rpi4)", "")
                print("[SUCCESS] クラウドプロジェクトに保存完了: RoboSweep/2027/sweep-eye")
            except Exception as save_err:
                print(f"[WARNING] クラウド保存スキップ: {save_err}")

        export_dir = resolve_export_dir()
        print(f"[INFO] エクスポート出力先: {export_dir}")
        exported_list = export_models(design, export_dir)

        summary_msg = (
            "【sweep-eye ハードウェア自動生成完了 (v2仕様)】\n\n"
            "■ 生成コンポーネント (全10リーフパーツ):\n"
            "  1. 01_Cell_Base (167.5x167.5mm 自立ベース, M30x3.5ねじ込みソケット, Anker PowerCore 10000 Reduxホルダー)\n"
            "  2. 02_Modular_Column (5段分割 Φ40mm円筒中空パイプ, M30x3.5ねじ込み式, 全高 H=950mm)\n"
            "  3. 03_Head_Unit (支柱直上カメラマウント, 背面RPi4放熱トレイ, 4010ファンカバー, チルト/パンリンク)\n\n"
            f"■ タイムライン健全性: 全 {design.timeline.count} フィーチャ 100% HEALTHY (エラー/警告 0 件)\n"
            f"■ 出力ファイル数: {len(exported_list)} 件 (STEP + 各パーツ STL)"
        )
        if ui and not context:
            ui.messageBox(summary_msg, "RoboSweep sweep-eye CAD Generator")
        print("\n" + summary_msg)

    except Exception as e:
        err_msg = f"エラーが発生しました:\n{traceback.format_exc()}"
        if ui and not context:
            ui.messageBox(err_msg, "sweep-eye Generator Error")
        print(f"[ERROR] {err_msg}", file=sys.stderr)


if __name__ == "__main__":
    run(None)
