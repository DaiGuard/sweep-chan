# sweep_eye Software

Raspberry Pi 4 上で動作する RoboSweep ビジョン俯瞰監視システムです。

---

## 主な機能

1. **カメラ映像取得 & 射影変換 (`capture/`)**:
   - レンズ歪み補正 (OpenCV `undistort`)
   - コース四隅マーカーに基づく透視変換 (16×8 マス全体をフラットな真上ビューへ変換)
2. **黄色ボール検出 (`vision/`)**:
   - HSV/LAB 色空間によるボール領域抽出
   - ボール中心座標・コースグリッド `(col, row)` マッピング
3. **エージェント追跡 (`tracking/`)**:
   - ArUco マーカーまたは天面カラーマーカーによる `(x, y, yaw)` 推定
4. **通信配信 (`comm/`)**:
   - `sweep_common` 仕様に準拠した UDP + MessagePack + CRC-16 パケット配信 (20〜50Hz)
5. **デバッグ画面 (`ui/`)**:
   - リアルタイムカメラ映像への認識枠・座標重畳表示

---

## 開発環境

- **言語**: Python 3.10+
- **パッケージマネージャー**: `uv`
- **主要依存**: `opencv-python`, `msgpack`, `numpy`
