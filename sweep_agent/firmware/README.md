# sweep_agent Firmware

M5Stack CoreS3 Lite (ESP32-S3) 向け自律走行制御ファームウェアです。

---

## 開発環境 & ビルドターゲット

- **フレームワーク**: ESP-IDF v5.3.5 (C++17 / C++20)
- **ビルドターゲット**:
  - 実機ターゲット: ESP32-S3 (`esp32s3`)
  - シミュレーションターゲット: Linux x86-64 (`linux`)
- **OS**: FreeRTOS

---

## Linux ターゲットビルド & シミュレーション実行手順

シミュレーション実行時は、ESP-IDF の Linux ネイティブターゲット機能を用いてファームウェアバイナリ（`sweep_agent_firmware.elf`）をビルドし、POSIX 共有メモリ（`/sweep_sim_ipc`）を介して Genesis 物理シミュレータ（`sweep_sim`）と同期します。

### 1. ファームウェアビルド
```bash
cd sweep_agent/firmware
source /home/dai_guard/esp/esp-idf/export.sh
idf.py --preview set-target linux
idf.py build
```

### 2. HIL 統合テスト実行
```bash
cd ../../
PYTHONPATH=.:sweep_sim/src uv run --project sweep_sim --with pytest pytest sweep_sim/tests/test_sim_firmware_hil.py -v -s
```

---

## タスク構成

- **Core 0 / Comm**:
  - `CommTask`: WiFi UDP 通信、CRC-16 検証、MessagePack デコード/エンコード (10〜20Hz)
- **Core 1 / Realtime Control**:
  - `SensorTask`: エンコーダ、IMU、赤外線壁センササンプリング、オドメトリ更新 (100Hz)
  - `ControlTask`: モーションコントローラ、壁センサ姿勢補正、車輪速度制御 (50Hz)
  - `NavTask`: 自律走行シーケンス、迷路探索ナビゲーション (20Hz)

---

## ディレクトリ構成

```tree
firmware/
├── CMakeLists.txt
├── main/
│   ├── CMakeLists.txt
│   └── main.cpp        # FreeRTOS タスク初期化 & 自律シーケンス
└── components/
    ├── agent_hal/      # ハードウェア抽象化 (Linux IPC / ESP32-S3)
    ├── odometry/       # 差動駆動オドメトリ計算 & 自己位置推定
    ├── drivers/        # モーションコントローラ (直進・旋回・壁姿勢補正)
    ├── navigation/     # 迷路探索 (足立法 / Flood Fill)
    ├── vision/         # 黄色ボール重心認識
    ├── comm/           # UDP MessagePack 通信クライアント
    └── state_machine/  # 競技動作ステートマシン
```
