# sweep_eye Simulation Models

NVIDIA Isaac Sim / Blender 用のビジョン俯瞰システム（俯瞰カメラ）シミュレーションモデル格納ディレクトリです。

---

## 採用カメラ仕様 (Camera Specifications)

- **製品名**: Arducam 8MP IMX219 175 Degree Ultra Wide Angle Raspberry Pi Camera Module
- **型番 (SKU)**: B0392
- **イメージセンサ**: Sony IMX219 (1/4 インチ CMOS)
- **解像度**: 3280 × 2464 ピクセル (8 Megapixel)
- **センサ寸法**: 3.68 mm (H) × 2.76 mm (V)
- **レンズ焦点距離 (f)**: 1.3 mm, F2.0
- **画角 (FOV)**:
  - 水平 (Horizontal): 155°
  - 垂直 (Vertical): 115°
  - 対角 (Diagonal): 175°

---

## 幾何学的配置と視野カバレッジ計算

### コース寸法
- コース走行エリア: 幅 2,880 mm × 奥行 1,440 mm (16×8 マス)
- ベース床寸法: 幅 2,940 mm × 奥行 1,500 mm (各辺 30 mm マージン含む, $x: -0.03 \sim 2.91\text{ m}$, $y: -0.03 \sim 1.47\text{ m}$)

### 設置位置と幾何計算
- **設置位置**: ロボットスタート位置 SW(0, 0) セル中心直上
  - 座標: $(x = 0.09\text{ m}, y = 0.09\text{ m}, z = 0.95\text{ m})$（高さ 950 mm）
- **対角最遠点（北東 NE 外枠端）へのカバレッジ**:
  - 水平距離: $\Delta x = 2.91\text{ m} - 0.09\text{ m} = 2.82\text{ m}$
  - 垂直距離: $\Delta y = 1.47\text{ m} - 0.09\text{ m} = 1.38\text{ m}$
  - 平面対角距離: $d_{\max} = \sqrt{2.82^2 + 1.38^2} \approx 3.14\text{ m}$
  - 最遠角を見込む半画角: $\theta_{\max} = \arctan\left(\frac{3.14}{0.95}\right) \approx 73.2^\circ$
  - Arducam 175° レンズの対角半画角は $87.5^\circ$ であり、$\theta_{\max} \approx 73.2^\circ$ は十分な周辺歪みマージン（約 $14.3^\circ$）を確保して視野内に収まります。
- **近傍点（南西 SW 外枠端）へのカバレッジ**:
  - 平面距離: $\sqrt{(-0.12)^2 + (-0.12)^2} \approx 0.17\text{ m}$
  - 半画角: $\arctan(0.17 / 0.95) \approx 10.1^\circ$（完全に視野内）
- **カメラ姿勢**: 足元（SW 外枠角）から奥（NE 外枠角）までを均等に収めるピッチ調整姿勢（注視点 $(1.05\text{ m}, 0.53\text{ m}, 0.0\text{ m})$ 付近）
  - 方位角 (Yaw): 東向きから北へ約 $25.02^\circ$（USD Z 軸回転 $rz = -64.983^\circ$）
  - 見下ろし傾き角 (Pitch/Tilt): 鉛直真下から前方に約 $44.0^\circ$（USD X 軸回転 $rx = 44.0^\circ$）
  - USD 回転定義: `xformOp:rotateXYZ = (44.0, 0.0, -64.983)`
  - ピッチ角を約 13.5° 下げることで、画面手前側の SW(0, 0) 外枠角の見切れを完全に解消し、足元から奥（NE角）までのコース全域をバランス良く視野内に収めます。

---

## USD モデル構成

- **[sweep_eye_camera.usda](file:///home/dai_guard/Workspaces/sweep-chan/sweep_sim/models/sweep_eye/sweep_eye_camera.usda)**: Arducam 175° 俯瞰カメラ USD (ASCII) 定義
- **[sweep_eye.usd](file:///home/dai_guard/Workspaces/sweep-chan/sweep_sim/models/sweep_eye/sweep_eye.usd)**: Isaac Sim 連携用バイナリ USD モデル

### UsdGeom.Camera プロパティ設定値
```usda
def Camera "Camera"
{
    float focalLength = 1.3
    float horizontalAperture = 3.68
    float verticalAperture = 2.76
    float2 clippingRange = (0.01, 10.0)
    token projection = "perspective"
}
```

