# sweep_eye

RoboSweep 競技用ビジョン俯瞰システム（俯瞰監視装置）の設計・開発パッケージです。
Raspberry Pi 4 を使用した俯瞰画像処理ソフトウェアと、カメラ支持マウント治具（Fusion360）を包含します。

---

## 主な役割

- フィールド上空からの俯瞰カメラ映像の取得・レンズ歪み補正・透視変換 (16×8 マスへの正射投影)
- コース上の黄色ボール位置・残数検出
- エージェント（`sweep_agent`）のリアルタイム位置 `(x, y)` & 姿勢 `yaw` トラッキング
- WiFi (UDP + MessagePack + CRC-16) によるエージェントへのグローバル情報常時ブロードキャスト

---

## ディレクトリ構成

- **[software/](file:///home/dai_guard/Workspaces/sweep-chan/sweep_eye/software)**: Raspberry Pi 4 向け画像認識・通信配信プログラム (Python)
  - `capture/`: カメラキャプチャ・歪み補正・透視変換
  - `vision/`: ボール認識・迷路構造照合
  - `tracking/`: エージェント位置・姿勢検出
  - `comm/`: UDP 配信サーバー (MessagePack + CRC-16)
  - `ui/`: デバッグ・審判用オーバーレイ表示
- **[hardware/](file:///home/dai_guard/Workspaces/sweep-chan/sweep_eye/hardware)**: Fusion360 によるカメラマウント・治具設計
  - フィールド支柱・フレーム用クランプマウント
  - Raspberry Pi 4 & カメラケース
  - 3Dプリント用 STL / STEP
