# ハードウェア構成・GPIOピン配列仕様

> **参照元**: Google Drive `Public/RoboSweep2027/`
> - `システム構成比較.pptx` / `システム構成比較_20261202追記鈴木.pptx` (.pdf)
> - `ピン配列一覧.xlsx`

---

## 1. 機体ハードウェア構成比較

| 構成要素 | 自機候補（M5Stack CoreS3 Lite 軸 / T301 確定版） | 他機候補（ESP32-DevKitC-32E 軸 / 2026-12-02追記含む） |
| :--- | :--- | :--- |
| **メインMCU** | M5Stack CoreS3 Lite (ESP32-S3 / M-Bus 30P 2.54mm 2×15 SMD ショートピンヘッダ `PinHeader_2x15_P2.54mm_Vertical_SMD`・裏面手はんだ DNP) | ESP32-DevKitC-32E (ESP32-WROOM-32E) |
| **基板構成（4基板）** | メイン(`43.0×38.1mm`, 4層) / バッテリ(`48.0×37.0mm`, 2層) / センサ(`75.0×25.0mm`, 2層) / カメラ(`29.0×33.6mm`, 2層) | — |
| **足回り駆動** | Roller485 Lite ×2（Port A 独立I2C `GPIO1/2` / Grove `HY2.0-4P` `ZX-HY2.0-4PZZ` (`C7429580`), アドレス `0x64`/`0x65`, VBAT直結） | DCモータ `NFP-D1618` ×2 + モータドライバ `DRV8835` ×2組（秋月 `M-15673`） + エンコーダ `AS5047P` ×2（SPI） |
| **距離センサ（4方向）** | φ3mm ペア `L-31ROPT1C` + `OSI5FU3A11C` ×4（リードピッチ 2.54mm、右前・左前・右・左） + センサ基板側マルチプレクサ `CD4052BM96` + `AO3400A` ×4 | `ST-1KL3A` + `SFH4550` ×4 + マルチプレクサ `CD4052BPWR` |
| **IMU** | CoreS3 内蔵 IMU (BMI270 / 内部I2C `GPIO11/12` 独立) | 外付け IMU（SPI接続） |
| **ボール検出** | 外付け `Seeed XIAO ESP32 S3 Sense`（`camera-board` 搭載、UART `JST-ZH 4P` L型THT `S4B-ZR` (`C157924`) 接続） | `Seeed XIAO ESP32 S3 Sense` ×2（UART2） |
| **射出・回収機構** | アーム型: `FEETECH STS3032` ×2（肩・ハンド / `GPIO7` 単線半二重 1Mbps / 専用6V降圧給電） | 射出モータ `POLOLU-3055`（PWM）、射出サーボ `F-13-12947-2`（PWM）、欠け歯車位置エンコーダ `AS5047P`（SPI）、予備取り込みモータ `F-05-12948-0` |
| **バッテリ** | Li-ion `18350 × 2S`（公称 7.4V / 6.0〜8.4V、`Keystone 1098` 2セルホルダ［タブ90°曲げ長穴PTH貫通実装で 48×37mm 基板に収容］・`SHOU HAN MSK12C02` (`C431540`) 電源SW・フル保護回路付きバッテリボード） | Li-Po 3S（`TURNIGY nano-tech 450mAh`） |

---

## 2. GPIOピン割当（`ピン配列一覧.xlsx` ＋ T301 M-Bus 実機確認反映）

### 2.1 M5Stack CoreS3 Lite (ESP32-S3 / M-Bus 30P)

- **Port A (独立外部 I2C / M-Bus Pin 20, 19)**: `GPIO1` (SCL), `GPIO2` (SDA) — 走行モータ（Roller485 Lite ×2, `0x64` / `0x65`）専用バス。CoreS3 内部 I2C（`GPIO11/12`: AXP2101 `0x34`, FT6336U `0x38`, BM8563 `0x51`, BMI270 `0x69`）とは物理的に分離済み。
- **Port B (GROVE I/O / M-Bus Pin 4, 10)**: `GPIO8` — バッテリ電圧 `VBAT` 分圧監視（100kΩ/33kΩ, 8.4V→2.08V, ADC1）、`GPIO9` — 距離センサ[切替]（`CD4052B` X-COM 出力, ADC1）。
- **Port C (UART / M-Bus Pin 16, 15)**: `GPIO17` (TXD), `GPIO18` (RXD) — 外部カメラ（`camera-board` / Seeed XIAO ESP32 S3 Sense, `JST-ZH 4P` 接続）。
- **M-Bus 汎用 GPIO（全10本中の残り4本）**:
  - `GPIO5` (M-Bus Pin 8) / `GPIO6` (M-Bus Pin 21) — マルチプレクサ `CD4052B` 切替 `A` / `B`（デジタル出力）
  - `GPIO10` (M-Bus Pin 2) — 壁センサ IR LED 発光イネーブル `LED_EN`（`CD4052B` Y-COM 経由で外乱光キャンセル対応）
  - `GPIO7` (M-Bus Pin 22) — シリアルサーボ `FEETECH STS3032` ×2 通信（UART1 単線オープン・ドレイン半二重 1Mbps、外部 1.0kΩ 3.3V プルアップ＋33Ω＋ESD）
  - ※ 旧案の `GPIO15, 16, 39, 40` は CoreS3 M-Bus 30ピン未引出のため上記へ再割当。内蔵スピーカ（`GPIO13`）は完全温存。
- **制約・使用不可ピン**:
  - **使用不可**: `GPIO4` (LCD_DC), `GPIO11/12` (内部 SYS I2C 専用), `GPIO13/14` (内蔵スピーカ/I2S), `GPIO19/20` (Native USB OTG/CDC), `GPIO22-25` (未実装), `GPIO26-37` (内部Flash/PSRAM/SPI), `GPIO43/44` (UART0)
  - **Strapping ピン注意**: `GPIO0, 3, 45, 46`（特に `GPIO0`, `GPIO45` への外部プルアップ/ダウン接続禁止）

### 2.1.1 外付けカメラ基板 `camera-board`（Seeed XIAO ESP32 S3 Sense）

- **UART1（メイン基板通信 / `JST-ZH 4P`）**: `D4` (`GPIO5`, TX) → CoreS3 `GPIO18 (RX)`、`D5` (`GPIO6`, RX) ← CoreS3 `GPIO17 (TX)`（`D6/D7` の起動時 ROM ブートログ干渉を回避）
- **LED**: 3V3 電源 LED ×1、状態 LED ×1（`D3` / `GPIO4`）
- **5V 給電**: `5V_IN` → `SS34`（逆流防止ショットキー）→ XIAO `5V` ピン（USB-C 同時接続保護）
- **競合回避・未使用**: `D0/D1` (`GPIO1/2`)、`D2` (`GPIO3`, Strapping)、`D6/D7` (UART0)、`D8–D10` (`GPIO7–9`, 内蔵 microSD SPI) は未使用（NC）とし完全温存。

### 2.2 ESP32-DevKitC-32E (ESP32-WROOM-32E)

- **VSPI (IMU / 左エンコーダ / 右エンコーダ)**: `GPIO18` (SCLK), `GPIO19` (MISO), `GPIO23` (MOSI) / CS: `GPIO4` (CS1), `GPIO13` (CS2), `GPIO27` (CS3)
- **UART2 (外部カメラ通信)**: `GPIO16` (RXD2), `GPIO17` (TXD2)
- **モータ・サーボ PWM**: `GPIO25` / `GPIO26` — 左輪モータ制御、`GPIO32` — 射出モータ、`GPIO33` — 射出サーボ
- **距離センサ・アナログ入力**: `GPIO34` — 距離センサ[切替]（入力専用）、`GPIO35` — バッテリ電圧（入力専用）、`GPIO21` / `GPIO22` — マルチプレクサ切替 A / B、`GPIO14` — LED制御[切替]
- **制約・使用不可ピン**:
  - **使用不可**: `GPIO1/3` (USB-UART `UART0`), `GPIO6-11` (内部SPI Flash専用・使用厳禁), `GPIO37/38` (未引出)
  - **注意**: `GPIO34, 35, 36, 39` は入力専用（出力・PWM・内部プルアップ/ダウン不可）。Wi-Fi使用時は ADC2 系ピンでアナログ入力不可。`GPIO0, 2, 5, 12, 15` は Strapping ピン。
