# ハードウェア構成・GPIOピン配列仕様

> **参照元**: Google Drive `Public/RoboSweep2027/`
> - `システム構成比較.pptx` / `システム構成比較_20261202追記鈴木.pptx` (.pdf)
> - `ピン配列一覧.xlsx`

---

## 1. 機体ハードウェア構成比較

| 構成要素 | 自機候補（M5Stack CoreS3 Lite 軸） | 他機候補（ESP32-DevKitC-32E 軸 / 2026-12-02追記含む） |
| :--- | :--- | :--- |
| **メインMCU** | M5Stack CoreS3 Lite (ESP32-S3) | ESP32-DevKitC-32E (ESP32-WROOM-32E) |
| **足回り駆動** | Roller485 Lite ×2（I2C接続） | DCモータ `NFP-D1618` ×2 + モータドライバ `DRV8835` ×2組（秋月 `M-15673`） + エンコーダ `AS5047P` ×2（SPI） |
| **距離センサ（4方向）** | `ST-1KL3A` + `SFH4550` ×4（右前・左前・右・左） + マルチプレクサ `CD4052BPWR` | `ST-1KL3A` + `SFH4550` ×4 + マルチプレクサ `CD4052BPWR` |
| **IMU** | CoreS3 内蔵 IMU (BMI270 / I2C) | 外付け IMU（SPI接続） |
| **ボール検出** | CoreS3 内蔵 Camera または外付け `Seeed XIAO ESP32 S3 Sense`（UART） | `Seeed XIAO ESP32 S3 Sense` ×2（UART2） |
| **射出・回収機構** | アーム型: `FEETECH STS3032` ×2（肩・ハンド / UART） | 射出モータ `POLOLU-3055`（PWM）、射出サーボ `F-13-12947-2`（PWM）、欠け歯車位置エンコーダ `AS5047P`（SPI）、予備取り込みモータ `F-05-12948-0` |
| **バッテリ** | — | Li-Po 3S（`TURNIGY nano-tech 450mAh`） |

---

## 2. GPIOピン割当（`ピン配列一覧.xlsx` 準拠）

### 2.1 M5Stack CoreS3 Lite (ESP32-S3)

- **Port A (I2C)**: `GPIO1` (SCL), `GPIO2` (SDA) — 走行モータ（Roller485）通信。内部I2C（AXP2101 `0x34`, FT6336U `0x38`, BM8563 `0x51`, BMI270 `0x69`）と同一バス共有のためアドレス競合に注意。
- **Port B (GROVE I/O)**: `GPIO8` — バッテリ電圧測定（アナログ入力）、`GPIO9` — 距離センサ[切替]（アナログ入力）。
- **Port C (UART)**: `GPIO17` (RXD), `GPIO18` (TXD) — 外部カメラ通信。
- **M-Bus 汎用GPIO**:
  - `GPIO15` / `GPIO16` — マルチプレクサ `CD4052BPWR` 切替 A / B（デジタル出力）
  - `GPIO39` (RX) / `GPIO40` (TX) — シリアルサーボ通信（UART、JTAG未使用時）
  - その他利用可能空きピン: `GPIO5-7, 10, 21, 38, 41-42, 47-48`
- **制約・使用不可ピン**:
  - **使用不可**: `GPIO4` (LCD_DC), `GPIO14` (I2S_BCLK), `GPIO19/20` (Native USB OTG/CDC), `GPIO22-25` (未実装), `GPIO26-37` (内部Flash/PSRAM), `GPIO43/44` (UART0/I2S)
  - **Strapping ピン注意**: `GPIO0, 3, 45, 46`（特に `GPIO0`, `GPIO45` への外部プルアップ/ダウン接続禁止）

### 2.2 ESP32-DevKitC-32E (ESP32-WROOM-32E)

- **VSPI (IMU / 左エンコーダ / 右エンコーダ)**: `GPIO18` (SCLK), `GPIO19` (MISO), `GPIO23` (MOSI) / CS: `GPIO4` (CS1), `GPIO13` (CS2), `GPIO27` (CS3)
- **UART2 (外部カメラ通信)**: `GPIO16` (RXD2), `GPIO17` (TXD2)
- **モータ・サーボ PWM**: `GPIO25` / `GPIO26` — 左輪モータ制御、`GPIO32` — 射出モータ、`GPIO33` — 射出サーボ
- **距離センサ・アナログ入力**: `GPIO34` — 距離センサ[切替]（入力専用）、`GPIO35` — バッテリ電圧（入力専用）、`GPIO21` / `GPIO22` — マルチプレクサ切替 A / B、`GPIO14` — LED制御[切替]
- **制約・使用不可ピン**:
  - **使用不可**: `GPIO1/3` (USB-UART `UART0`), `GPIO6-11` (内部SPI Flash専用・使用厳禁), `GPIO37/38` (未引出)
  - **注意**: `GPIO34, 35, 36, 39` は入力専用（出力・PWM・内部プルアップ/ダウン不可）。Wi-Fi使用時は ADC2 系ピンでアナログ入力不可。`GPIO0, 2, 5, 12, 15` は Strapping ピン。
