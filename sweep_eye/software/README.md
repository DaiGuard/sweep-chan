# sweep_eye Software

Raspberry Pi 4 上で動作する RoboSweep ビジョン俯瞰監視システムです。

---

## カメラハードウェア仕様

本システムではフィールド全体（2,880 mm × 1,440 mm）を上空約 1.8〜2.0 m から単一カメラで死角なく捉えるため、超広角魚眼カメラモジュールを採用します。

- **製品名**: Arducam 8MP IMX219 175 Degree Ultra Wide Angle Raspberry Pi Camera Module (SKU: B0392)
- **イメージセンサ**: Sony IMX219 8MP (1/4" 光学サイズ)
- **静止画解像度**: 3280 × 2464 pixels (8 Megapixels)
- **標準動作ビデオモード**: 1640 × 1232 @ 41fps / 1080p @ 47fps (高フレームレート処理用: 640 × 480 @ 206fps)
- **センサエリア**: 3.68 mm × 2.76 mm (対角 4.6 mm, ピクセルサイズ 1.12 µm)
- **レンズ仕様**:
  - 焦点距離: 1.3 mm
  - 口径比: F2.0
  - マウント: M12 Mount (Manual Focus)
  - 画角 (FOV): 155°(H) × 115°(V) × 175°(D)（超広角魚眼）
- **インターフェース**: MIPI CSI-2 (Raspberry Pi 4 互換)
- **基板寸法 / 電源**: 25 mm × 24 mm, ピーク消費電流 300 mA

---

## 主な機能と処理パイプライン

1. **カメラ映像取得 & 魚眼歪み補正・射影変換 (`capture/`)**:
   - **魚眼歪み補正 (`cv2.fisheye`)**:
     - 175° 超広角レンズ特有の大きな樽型歪みに対応するため、ピンホールモデルではなく `cv2.fisheye` モジュール（またはカンヌシ/等距離射影多項式モデル）を採用。
     - カメラ内部パラメータ $K$ および歪み係数 $D = [k_1, k_2, k_3, k_4]$ に基づき、`cv2.fisheye.initUndistortRectifyMap` と `cv2.remap` でリアルタイムに低遅延補正。
   - **透視変換 (ホモグラフィ)**:
     - 補正後画像からコース四隅マーカー（ArUco 等）を検出し、16×8 マス（2,880 mm × 1,440 mm）の真上正射投影画像へ変換（`cv2.getPerspectiveTransform`, `cv2.warpPerspective`）。
     - 画素座標 $(u, v)$ とコース物理座標 $(x, y)$ [mm] の相互変換を提供。
2. **黄色ボール検出 (`vision/`)**:
   - HSV/LAB 色空間によるボール領域抽出（影や照明ムラに強い閾値処理）
   - モルフォロジー演算・輪郭解析による重心特定
   - コースグリッド座標 `(col, row)` への高速マッピング
3. **エージェント追跡 (`tracking/`)**:
   - ArUco マーカーまたは天面カラーマーカーによるエージェントの現在位置 `(x, y)` [mm] および旋回角 `yaw` [deg/rad] 推定
4. **通信配信 (`comm/`)**:
   - `sweep_common` 仕様に準拠した UDP + MessagePack + CRC-16 パケット配信 (20〜30Hz ブロードキャスト)
5. **デバッグ画面 (`ui/`)**:
   - リアルタイムカメラ映像および正射投影ビューへの認識枠・グリッド・座標重畳表示

---

## 開発環境

- **言語**: Python 3.10+ (Google Python Style Guide 準拠)
- **パッケージマネージャー**: `uv`
- **主要依存**: `opencv-python` (または `opencv-python-headless`), `msgpack`, `numpy`

