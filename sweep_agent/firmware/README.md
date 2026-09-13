# sweep_agent Firmware

M5Stack CoreS3 Lite (ESP32-S3) 向け自律走行制御ファームウェアです。

---

## 開発環境

- **フレームワーク**: ESP-IDF v5.x (C++17 / C++20)
- **ターゲット MCU**: ESP32-S3 (`esp32s3`)
- **OS**: FreeRTOS (デュアルコア分離)

---

## タスク構成

- **Core 0**:
  - `CommTask`: WiFi UDP 通信、CRC-16 検証、MessagePack デコード/エンコード
  - `DiagTask`: システム電圧監視、デバッグログ
- **Core 1**:
  - `SensorTask`: 赤外線壁センササンプリング (100Hz, パルス発光差分計測)
  - `ControlTask`: `Roller485 Lite` RS485 制御、オドメトリ計算、PID 速度制御 (50Hz)
  - `NavTask`: メインステートマシン、拡張足立法迷路ナビゲーション (20Hz)
  - `VisionTask`: 内蔵カメラ GC0308 ボール検出 (探索・クランプ時のみ実行)
  - `ArmTask`: クランプサーボ開閉・投擲シーケンス

---

## ディレクトリ構成

```tree
firmware/
├── CMakeLists.txt
├── main/
│   ├── CMakeLists.txt
│   └── main.cpp
└── components/
    ├── hal/            # CoreS3 Lite ピン初期化・GPIO/ADC/I2C/UART
    ├── drivers/        # Roller485 Lite, 赤外線壁センサ, カメラ GC0308, サーボ
    ├── odometry/       # ホイールエンコーダ + IMU 姿勢推定
    ├── navigation/     # 迷路探索 (拡張足立法)
    ├── vision/         # 黄色ボール重心認識
    ├── comm/           # UDP MessagePack 通信クライアント
    └── state_machine/  # 競技動作ステートマシン
```
