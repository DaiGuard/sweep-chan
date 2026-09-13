# sweep_agent

RoboSweep 競技用自律走行エージェント（sweep-chan）の設計・開発パッケージです。
ボディー部、走行部、アーム部、電子回路、制御ファームウェアを包含します。

---

## ディレクトリ構成

- **[firmware/](file:///home/dai_guard/Workspaces/sweep-chan/sweep_agent/firmware)**: ESP-IDF (C++) による制御ファームウェア
  - ターゲット MCU: **M5Stack CoreS3 Lite** (ESP32-S3)
  - 走行制御: `Roller485 Lite` (RS485 通信)
  - センサ: 赤外線壁センサ (ADC/パルス発光)、内蔵 6 軸 IMU (BMI270)、内蔵カメラ (GC0308)
  - 通信: WiFi (UDP + MessagePack + CRC-16) による `sweep_eye` とのデータ連携
- **[circuit/](file:///home/dai_guard/Workspaces/sweep-chan/sweep_agent/circuit)**: KiCad による専用電子回路設計
  - 電源回路 (LiPo 降圧 5V/3A レギュレータ)
  - 赤外線壁センサ発光/受光回路
  - RS485 トランシーバー回路 (`Roller485 Lite` 通信用)
  - サーボ・スイッチ・インジケータ I/F
- **[hardware/](file:///home/dai_guard/Workspaces/sweep-chan/sweep_agent/hardware)**: Fusion360 による機構・シャーシ設計
  - ボディー部 (シャーシフレーム、CoreS3 Lite マウント、バッテリーホルダー)
  - 走行部 (`Roller485 Lite` マウント、駆動輪、支持球/キャスター)
  - アーム部 (ボールクランプ把持爪、開閉リンク機構、投擲部)
  - 3Dプリント用 STL、アセンブリ STEP、BOM

---

## 開発ガイドライン

- ファームウェアのコーディング規約: Google C++ Style Guide
- 回路設計: JLCPCB 表面実装サービス (SMT) を考慮したパーツ選定
- 機構設計: 3D プリンタでの造形公差 (0.2〜0.3mm) の確保
