# Vision & Software Development Rules (Raspberry Pi 4 / Python)

適用対象: `sweep_eye/software/`

## 技術スタック & 環境
- プラットフォーム: Raspberry Pi 4 (Raspberry Pi OS 64-bit)
- 言語: Python 3.10+ (Google Python Style Guide 準拠)
- パッケージ管理: `uv`
- ライブラリ: OpenCV (`cv2`), `msgpack`, `numpy`
- プロトコル連携: `sweep_common/protocol/` は `agent-protocol` が一元管理し、本コンポーネントは生成されたモジュールを参照のみとする。

## 設計原則
1. **歪み補正 & 正規化**:
   - 入力画像はレンズキャリブレーションデータに基づき歪み補正 (`undistort`) を行った後、コース四隅マーカーをもとに 16×8 マス（2880mm×1440mm）の真上平面へ透視変換（ホモグラフィ）すること。
   - すべての座標系はコース南西角を原点 `(0, 0)` とするミリメートル単位で管理すること。
2. **高速・低遅延処理**:
   - 画像処理ループは最低 20Hz、目標 30Hz 以上を維持すること。
   - 不要な重いモデルは避け、色空間 (HSV/LAB) 閾値処理と輪郭解析、ArUco マーカー検出を基本とすること。
3. **通信配信**:
   - `sweep_common` の UDP + MessagePack + CRC-16 仕様に厳密に従い、ブロードキャスト配信を行うこと。
