# sweep_agent Circuit (3ボード分割 電子回路設計)

`sweep_agent`（sweep-chan）搭載用のカスタム電子回路・PCB 設計パッケージ（KiCad）です。  
基板製造および表面実装（PCBA）は **JLCPCB** に依頼することを前提とし、デザインルールおよび部品選定（手配料無料の **Basic Parts** 優先）を JLCPCB に則って設計します。また、使用する IC などのマニュアル・スペックシートは **DigiKey** 経由で精査した推奨回路定数を採用します。

---

## 1. ボード分割アーキテクチャ (3ボード構成)

ロボットの構造・重量配分・電気的ノイズアイソレーション・メンテナンス性を考慮し、回路を以下の **3つの独立した基板** に分割して構成します。

```mermaid
graph TD
    subgraph BatteryBoard ["① バッテリボード (Battery Board)"]
        Cell["18350 Li-ion 2S (7.4V〜8.4V)"] --> RevProt["逆接保護 (AOD403 TO-252)"]
        RevProt --> FETSバイアス["70A ハイサイド FET 電源スイッチ (AOD403 TO-252)"]
        FETSバイアス --> Fuse["10A SMD ヒューズ (JFC2410-2100TS)"]
        Fuse --> XT30_OUT["XT30 出力 (最大 10A〜15A ピーク)"]
    end

    subgraph MainBoard ["② メインボード (Main Board)"]
        XT30_IN["XT30 電源入力"] --> V5_MCU_Buck["マイコン用 5V Buck (TI TPS5430DDAR 3A Basic)"]
        XT30_IN --> V5_SERVO_PoL["アクチュエータ用 5.5V PoL (Murata OKL-T/6-W12N-C 6A)"]
        XT30_IN --> MotorPwr["走行モータ電源分配 (V_BATT, 大容量バルクコン)"]
        XT30_IN --> FanPwr["ファンモータ電源直結 (V_BATT)"]
        XT30_IN --> VoltSense["バッテリ電圧監視 (分圧抵抗 + ADC)"]

        V5_MCU_Buck -->|理想ダイオード U5 MAX40200| MBus["M5Stack CoreS3 Lite 底面 M-Bus コネクタ"]
        MBus -->|起動完了後 GPIO HIGH| PowerGate["OKL 起動制御 (On/Off)"]
        PowerGate --> V5_SERVO_PoL

        V5_SERVO_PoL --> Servo1["FEETECH STS3032 #1 (5V, GND, SIG)"]
        V5_SERVO_PoL --> Servo2["FEETECH STS3032 #2 (5V, GND, SIG)"]
        MBus -->|UART1 半二重変換| Servo1
        MBus -->|UART1 半二重変換| Servo2

        MotorPwr --> Roller1["Roller485 Lite #1 (V_BATT, GND, A, B)"]
        MotorPwr --> Roller2["Roller485 Lite #2 (V_BATT, GND, A, B)"]
        MBus -->|UART2| RS485["半二重 RS485 (SP3485EN Basic)"]
        RS485 --> Roller1
        RS485 --> Roller2

        FanPwr --> FanConn["ファンモータ コネクタ (V_BATT, FAN_DRAIN)"]
        MBus -->|GPIO PWM| FanMOSFET["N-ch MOSFET + 還流ダイオード"]
        FanMOSFET --> FanConn

        V5_MCU_Buck --> SensorIF["センサーボード I/F コネクタ"]
        MBus -->|GPIO パルス x4| SensorIF
        SensorIF -->|受光アナログ x4| MBus
    end

    subgraph SensorBoard ["③ センサーボード (Sensor Board)"]
        SensorConn["メインボード I/F"]
        SensorConn --> MOSFET_Drv["パルス駆動 MOSFET (AO3400A x4)"]
        MOSFET_Drv --> IR_LEDs["ams OSRAM SFH4550 x4 (850nm ±3° 5mm: 手はんだ)"]
        PhotoTrs["光電子 ST-1KL3A x4 (可視光カット 3mm: 手はんだ)"] --> RC_Filters["RC ローパスフィルタ x4"]
        RC_Filters --> SensorConn
    end

    XT30_OUT ==>|電源ハーネス| XT30_IN
    SensorIF <==|多芯フラットケーブル / JST-PH| SensorConn
```

---

## 2. 各ボードの詳細仕様

### ① メインボード (`main_board/`)
- **ターゲット MCU 接続 & USB 逆流防止**:
  - M5Stack CoreS3 Lite 底面 M-Bus（2×15 30-pin メスヘッダー `J1`）直結。
  - **USB バックドライブ逆流防止 理想ダイオード `U5`**: CoreS3 Lite に USB-C を接続して書き込み・デバッグを行う際、内部 VBUS (5V) が M-Bus Pin 28 (`5V_IN`) を経由して TPS5430 出力レールへ逆流・過熱焼損する重大事故を防ぐため、J1 Pin 28 直前に超低ドロップ理想ダイオード IC **`U5: MAX40200AUK+T`**（SOT-23-5, LCSC: `C2649430`）を挿入。順方向ドロップは 500mA 通電時わずか約 43mV（$P \approx 21.5\text{mW}$、温度上昇 $+5.5^\circ\text{C}$、TSD マージン $>98^\circ\text{C}$）。バッテリ駆動時はほぼ無損失（4.96V）で給電し、USB 接続時は高速逆バイアス遮断（応答 1.2µs）により逆流電流を **<1µA に完全遮断**。
- **独立 2 系統電源回路 (5V_MCU / 5.5V_SERVO)**:
  - **マイコン用 5V (`5V_MCU`)**: **TI `TPS5430DDAR`**（3A 降圧 Buck, JLCPCB Basic, LCSC: `C9864`, [DigiKey マニュアル](https://www.digikey.jp/ja/products/detail/texas-instruments/TPS5430DDAR/1202815)）。CoreS3 Lite、センサ受光部、RS485 トランシーバーに常時給電。
  - **アクチュエータ用 5.5V (`5V_SERVO`)**: **Murata `OKL-T/6-W12N-C`**（6A PoL モジュール, LCSC: `C6248591`, [DigiKey マニュアル](https://www.digikey.jp/ja/products/detail/murata-power-solutions-inc/OKL-T-6-W12N-C/4908026)）。出力電圧はトリム抵抗 $R_3 = 1.20\,\text{k}\Omega$（JLCPCB Basic, LCSC: `C22765`）により高効率・高トルクな **5.5V**（実効 5.516V, 誤差 +0.29%）に最適化設定。**FEETECH STS3032** スマートシリアルサーボ 2 基へ最大 6A の電力を供給。
  - **シーケンシャル起動 (Power Gating)**: Negative Logic 仕様に基づき、単一 FET `Q1`（AO3400A）＋プルダウン抵抗 `R4`（10kΩ）で完全なフェールセーフ起動を実現。マイコン起動完了後に GPIO 44（SERVO_EN）を HIGH にして OKL を安全起動。サーボ突入電流（4A〜5A）によるマイコンのブラウンアウトリセットを完全防止（旧 Positive Logic 用の 2段インバータ Q2/R5 を削除し回路・部品点数を大幅に簡略化）。
- **ファンモータ電源 (ラジコン用 ESC 接続)**:
  - バッテリ電圧（V_BATT: 6.0V〜8.4V）から直接給電。
  - コネクタ: **JST `B3B-XH-A`** 3-pin（1: V_BATT, 2: GND, 3: PWM）。
  - CoreS3 Lite の GPIO から PWM 信号を出力し、ESC 経由でファンモータの回転数を高精度制御。
- **通信・サーボインターフェース**:
  - **Roller485 Lite 通信**: MaxLinear `SP3485EN-L/TR` 半二重 RS485 トランシーバー（JLCPCB Basic, LCSC: `C8963`）、120Ω 終端抵抗 `R6` ＆ 超小型 1P SMD DIP スイッチ **`SW1: DSIC01LS-P`**（XKB Connection, LCSC: **`C600988`**, SPST 2 端子スライド, ピッチ 2.54mm）、**JST `B4B-XH-A`** 4-pin コネクタ × 2 系統。
  - **FEETECH STS3032 サーボ**: 1-Wire 半二重 UART 変換回路 ＋ **JST `B3B-XH-A`** 3-pin コネクタ × 2 系統（1: 5V_SERVO, 2: GND, 3: SIG）。
  - **センサーボード接続**: **12-pin FPC/FFC コネクタ**（0.5mm/1.0mm ピッチ SMD フリップロック式）。薄型フレキシブルフラットケーブルにより狭小車体フレーム内の配線を最適化。
  - **バッテリ電圧監視**: 1/6 分圧抵抗（100kΩ / 20kΩ 1%）＋ 過電圧保護ダイオード。

### ② センサーボード (`sensor_board/`)
- **配置**: 車体外周・下部に配置し、前・後・左・右の 4 方向の壁面距離を測定。
- **発光素子**: **ams OSRAM `SFH4550`**（ピーク波長 850nm、半値角 ±3° 超狭指向角、5mm 砲弾型、[DigiKey マニュアル](https://www.digikey.jp/ja/products/detail/ams-osram-usa-inc/SFH-4550/1228066)）。パルス駆動用 N-ch MOSFET `AO3400A`（JLCPCB Basic, LCSC: `C20917`）によりピーク 150mA〜200mA でパルス発光。
- **受光素子**: **光電子 (KODENSHI) `ST-1KL3A`**（可視光カット黒色樹脂、3mm 砲弾型 フォトトランジスタ、受光ピーク 880nm）。外乱光ノイズ遮断用 RC ローパスフィルタ（$f_c \approx 16\text{kHz}$）を搭載。
- **JLCPCB 製造・実装方針（ハイブリッド実装）**:
  - `SFH4550` および `ST-1KL3A` は JLCPCB PCBA の対象外（未登録・スルーホール）。
  - 基板上には正確なスルーホールパッドを設計し、JLCPCB PCBA 発注データ（BOM/CPL）では **DNP（Do Not Populate: 未実装）** 指定。
  - SMD 部品（MOSFET、抵抗、コンデンサ、コネクタ）は JLCPCB で全自動表面実装し、納品後にユーザー自身で 90° 水平に曲げて手はんだ実装。

### ③ バッテリボード (`battery_board/`)
- **電源セル**: 18350 リチウムイオン二次電池 × 2 本直列（2S: 公称 7.4V、満充電 8.4V）。デュアルセル SMD バッテリホルダー **Keystone Electronics `1098`**（DigiKey: `36-1098-ND` / `5057792`, 高耐熱ナイロン46製, 金フラッシュ/ニッケルメッキ ステンレス接点）× 1 個を採用。
- **大容量ハイサイド FET 電源スイッチ (70A 定格・単一素子集約)**:
  - Alpha & Omega 大電流・超低オン抵抗 TO-252 パワー MOSFET `AOD403`（LCSC: `C28969`）単一素子を採用（並列化を全廃）。
  - オン抵抗 $R_{DS(on)} < 6.2\,\text{m}\Omega$（typ）/ $8\,\text{m}\Omega$（max）、許容電流 **70A 連続**（ピーク 140A）。
  - 小型スライドスイッチで Gate を接地制御。スイッチ接点には微小信号電流（約 84µA）しか流れず、アーク放電・接点劣化ゼロ。
  - 単一素子化により、素子間の電流偏りや熱暴走リスクを排除し信頼性を向上。
- **安全保護回路**:
  - 単一 10A SMD ヒューズ: Shenzhen JDT Fuse `JFC2410-2100TS`（2410 SMD, LCSC: `C136391`, 定格 125V 10A スローブロー/タイムディレイ, 並列全廃）。
  - 同一 `AOD403` による超低ドロップ逆接保護回路（10A 通電時ドロップ電圧わずか約 0.06V）。
  - 電源 ON インジケータ LED（緑色）。
- **配線 & コネクタ**:
  - 両面 3.0mm（120mil）極太パターン ＋ レジスト開口（はんだ盛りコーティング対応）。
  - 出力端子: **XT30PW-F**（基板直付けライトアングル、連続 15A / ピーク 30A 定格）。

---

## 3. ディレクトリ構成

```tree
sweep_agent/circuit/
├── README.md                    # 本ドキュメント
├── libraries/                   # 共通シンボル・フットプリント
│   ├── sweep_components.kicad_sym
│   └── sweep_footprints.pretty/
├── main_board/                  # ① メインボード
│   ├── main_board.kicad_pro
│   ├── main_board.kicad_sch
│   └── main_board.kicad_pcb
├── sensor_board/                # ② センサーボード
│   ├── sensor_board.kicad_pro
│   ├── sensor_board.kicad_sch
│   └── sensor_board.kicad_pcb
├── battery_board/               # ③ バッテリボード
│   ├── battery_board.kicad_pro
│   ├── battery_board.kicad_sch
│   └── battery_board.kicad_pcb
└── manufacturing/               # 発注用データ
    ├── main_board/              # Gerber, BOM, CPL
    ├── sensor_board/            # Gerber, BOM(DNP反映), CPL
    └── battery_board/           # Gerber, BOM, CPL
```

---

## 4. JLCPCB デザインルール & 製造ガイドライン

- **レイヤー構成**: 2層 FR-4, 1.6mm厚, 1oz銅箔, 緑レジスト/白シルク（JLCPCB 標準エコノミー）
- **配線ルール**:
  - 信号配線: 8mil (0.2mm) 以上 / クリアランス 8mil (0.2mm) 以上
  - 大電流配線（V_BATT, 5V_SERVO, GND）: 80〜120mil (2.0〜3.0mm) ＋ レジスト開口（はんだ盛り対応）
  - ビアサイズ: ドリル 0.35mm / 外径 0.65mm
- **PCBA 実装**:
  - 片面実装（Top 面優先）によりステンシル・セットアップ費用を最小化。
  - JLCPCB Basic Parts を最優先選定（手配料 $0）。
  - 未登録スルーホール部品（`SFH4550`, `ST-1KL3A`）は DNP 指定。
