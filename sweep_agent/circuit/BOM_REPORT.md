# sweep_agent 電子回路 部品選定書 & BOM (Bill of Materials)

本ドキュメントは、`sweep_agent`（M5Stack CoreS3 Lite 搭載走行ロボット）の 3 ボード構成（メインボード、センサーボード、バッテリボード）における詳細部品選定、データシート精査結果、推奨回路定数、および JLCPCB PCBA 発注用 BOM データを定義したものです。

---

## 1. メインボード (Main Board) BOM

- **基板概要**: マイコン用 5V 降圧 Buck、サーボ用 5.5V PoL、RS-485 通信、シリアルサーボ 1-Wire 半二重、ファンモータ制御、M-Bus 直結コネクタを搭載。
- **実装方針**: JLCPCB 片面 SMT 自動実装。手配料無料の **Basic Parts** を最優先選定。

| リファレンス | 品名 / 機能 | メーカー型番 | メーカー | LCSC Part # | パッケージ | 種別 | 定格 / 推奨回路定数 | 役割・機能説明 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **U1** | 5V 降圧 DC-DC Buck IC | `TPS5430DDAR` | Texas Instruments | **`C9864`** | SOIC-8-EP | **Basic** | 入力 5.5-36V, 出力 5V/3A, fsw=500kHz | マイコン・センサ・通信系用 5V 常時電源 (`5V_MCU`) |
| **L1** | パワーインダクタ | `SLO0630H150MTT` | Sunltech | **`C182182`** | SMD-0630 (7.3x6.6mm) | Extended | 15µH ±20%, Isat=5.0A, Irms=3.0A, DCR=115mΩ | TPS5430 スイッチング平滑用インダクタ |
| **D1** | ショットキーダイオード | `SS34` | MDD Microdiode | **`C8678`** | SMA (DO-214AC) | **Basic** | 40V, 3A, Vf=0.5V @ 3A | TPS5430 キャッチダイオード（フリーホイーリング） |
| **U5** | 超低ドロップ理想ダイオード IC | `MAX40200AUK+T` | Analog Devices / Maxim | **`C2649430`** | SOT-23-5 | Extended | 1.5V-5.5V, 1A, Vf≈43mV @ 500mA | CoreS3 USB 接続時の 5V_MCU 逆流完全遮断保護（超低ドロップ・低発熱） |
| **C1** | 入力高周波コンデンサ | `GRM21BR61H106KE43L` | Murata Electronics | **`C440198`** | 0805 | **Basic** | 10µF 50V X5R ±10% | TPS5430 入力高周波バイパスコンデンサ |
| **C2, C3** | 出力平滑コンデンサ x2 | `CL31A226KAHNNNE` | Samsung | **`C12891`** | 1206 | **Basic** | 22µF 25V X5R ±10% x2 (計 44µF) | TPS5430 出力平滑・リップル抑制用 MLCC |
| **C4** | 入力バルク電解コンデンサ | `RVE100UF35V67RV0072` | KNSCHA | **`C2836437`** | SMD (D6.3xL7.7mm) | Extended | 100µF 35V 低ESR (600mΩ) | バッテリ入力ライン (V_BATT) 電圧ドロップ防止用バルクコン |
| **C5** | 出力バルク MLCC | `CL31A107MQHNNNE` | Samsung | **`C15008`** | 1206 | **Basic** | 100µF 6.3V X5R ±20% | 5V_MCU レール過渡応答改善用バルク MLCC |
| **C6** | ブートストラップコンデンサ | `0603B103K500NT` | Fenghua | **`C57112`** | 0603 | **Basic** | 10nF (0.01µF) 50V X7R | TPS5430 BOOT-PH ピン間ブートストラップ |
| **R1** | フィードバック分圧抵抗 (High) | `0603WAF1002T5E` | UNI-ROYAL | **`C2906982`** | 0603 | Extended | 10.0kΩ 1% 100mW | TPS5430 出力電圧設定 (ハイサイド) |
| **R2** | フィードバック分圧抵抗 (Low) | `0603WAF3241T5E` | UNI-ROYAL | **`C22994`** | 0603 | Extended | 3.24kΩ 1% 100mW (Vout=4.989V) | TPS5430 出力電圧設定 (ローサイド) |
| **U2** | 6A 非絶縁 PoL モジュール | `OKL-T/6-W12N-C` | Murata Power Solutions | **`C6248591`** | SMD-11 (12.2x12.2x7.2mm) | Extended | 入力 4.5-14V, 出力 5.5V/6A, Negative Logic | サーボモータ駆動専用 5.5V 電源 (`5V_SERVO`) |
| **C7, C8** | OKL 入力コンデンサ x2 | `CL31A226KAHNNNE` | Samsung | **`C12891`** | 1206 | **Basic** | 22µF 25V X5R ±10% x2 (計 44µF) | OKL-T 入力高周波デカップリング |
| **C9, C10** | OKL 出力コンデンサ x2 | `CL31A226KAHNNNE` | Samsung | **`C12891`** | 1206 | **Basic** | 22µF 25V X5R ±10% x2 (計 44µF) | OKL-T 出力平滑・過渡応答改善用 MLCC |
| **R3** | OKL 出力 Trim 抵抗 | `0603WAF1201T5E` | UNI-ROYAL | **`C22765`** | 0603 | **Basic** | 1.20kΩ 1% 100mW (Vout=5.516V) | OKL-T Trim ピン - GND 間 5.5V 出力設定抵抗 (手配料無料 Basic Parts) |
| **Q1** | OKL 起動制御 N-FET | `AO3400A` | Alpha & Omega | **`C20917`** | SOT-23 | **Basic** | 30V 5.7A, Vgs(th)=0.65-1.45V | フェールセーフ・シーケンシャル起動 単一スイッチ (Negative Logic 駆動) |
| **R4** | OKL 起動制御プルダウン抵抗 | `0805W8F1002T5E` | UNI-ROYAL | **`C17414`** | 0805 | **Basic** | 10kΩ 1% 125mW | Q1 Gate プルダウン抵抗 (未初期化時 OFF 維持) |
| **U3** | RS-485 トランシーバー IC | `SP3485EN-L/TR` | MaxLinear | **`C8963`** | SOIC-8 | **Basic** | 3.3V, 半二重, 10Mbps, ±15kV ESD | Roller485 Lite 通信用トランシーバー |
| **C11** | RS-485 VCC パスコン | `0603B104K500NT` | Fenghua | **`C14663`** | 0603 | **Basic** | 0.1µF (100nF) 50V X7R | SP3485 電源高周波デカップリング |
| **R6** | RS-485 120Ω 終端抵抗 | `0805W8F1200T5E` | UNI-ROYAL | **`C17972`** | 0805 | **Basic** | 120Ω 1% 125mW | RS-485 差動ライン A-B 間 終端抵抗 |
| **SW1** | 終端抵抗 有効/無効 スイッチ | `DSIC01LS-P` | XKB Connection | **`C600988`** | SMD (ピッチ 2.54mm, 2P) | Extended | SPST, 25mA 24V | 120Ω 終端抵抗 ON/OFF 切り替え 1P SMD DIP スイッチ |
| **R7, R8** | RS-485 フェールセーフバイアス | `0603WAF4701T5E` | UNI-ROYAL | **`C23162`** | 0603 | **Basic** | 4.7kΩ 1% 100mW x2 | A 信号 3.3V プルアップ & B 信号 GND プルダウン |
| **D2** | RS-485 保護 TVS ダイオード | `PSM712-LF-T7` | ProTek Devices | **`C32677`** | SOT-23 | **Basic** | 非対称 TVS (+12V/-7V, 19V クランプ) | RS-485 差動ライン A/B 静電気・サージ保護 |
| **Q3** | ファン駆動 N-FET | `AO3400A` | Alpha & Omega | **`C20917`** | SOT-23 | **Basic** | 30V 5.7A, Rds(on) < 28mΩ | ファンモータ PWM ローサイドスイッチ |
| **D3** | ファン還流ダイオード | `SS34` | MDD Microdiode | **`C8678`** | SMA (DO-214AC) | **Basic** | 40V 3A ショットキー | モータ PWM OFF 時逆起電力吸収ダイオード |
| **R9** | ファン Gate 直列抵抗 | `0603WAF1000T5E` | UNI-ROYAL | **`C22775`** | 0603 | **Basic** | 100Ω 1% 100mW | PWM ゲートリンギング防止ダンピング抵抗 |
| **R10** | ファン Gate プルダウン抵抗 | `0805W8F1002T5E` | UNI-ROYAL | **`C17414`** | 0805 | **Basic** | 10kΩ 1% 125mW | マイコン起動中 ファン誤回転防止プルダウン |
| **U4** | 1-Wire UART トライステートバッファ | `SN74LVC1G126DBVR` | Texas Instruments | **`C7834`** | SOT-23-5 | Extended | 1.65V-5.5V, 32mA 出力, トライステート | FEETECH STS3032 半二重方向制御バッファ |
| **R11** | 1-Wire バス プルアップ抵抗 | `0603WAF4701T5E` | UNI-ROYAL | **`C23162`** | 0603 | **Basic** | 4.7kΩ 1% 100mW | サーボ SIG ライン 5V_SERVO プルアップ |
| **R12, R13** | バッテリ電圧監視 分圧抵抗 | `0603WAF1003T5E` / `0603WAF2001T5E` | UNI-ROYAL | **`C25803`** / **`C22975`** | 0603 | **Basic** | 100kΩ 1% (R12), 20kΩ 1% (R13) | バッテリ電圧 1/6 分圧 (8.4V $\rightarrow$ 1.40V) |
| **C12** | バッテリ電圧監視 フィルタコン | `0603B104K500NT` | Fenghua | **`C14663`** | 0603 | **Basic** | 0.1µF 50V X7R | ADC 入力ノイズ除去フィルタ |
| **D4, D5** | 電源インジケータ LED | `KT-0805G` (緑), `KT-0603R` (赤) | Hubei KENTO | **`C2297`**, **`C2286`** | 0805 / 0603 | **Basic** | 20mA, 緑 / 赤 | 5V_MCU 正常 (緑) & 5V_SERVO 正常 (赤) |
| **R14, R15** | LED 電流制限抵抗 x2 | `0603WAF1001T5E` | UNI-ROYAL | **`C21190`** | 0603 | **Basic** | 1.0kΩ 1% 100mW x2 | LED 通電電流制限 (約 3mA) |
| **J1** | M5Stack CoreS3 Lite M-Bus | `PM254-2-15-Z-8.5` | HCTL | **`C2897416`** | 2x15P スルーホール (P=2.54mm) | Extended | 30ピン メスピンソケット (高さ8.5mm) | CoreS3 Lite 底面 M-Bus 直結コネクタ |
| **J2, J3** | 走行モータ コネクタ x2 | `B4B-XH-A(LF)(SN)` | JST | **`C144395`** | 4P スルーホール (P=2.5mm) | Extended | 4ピン (V_BATT, GND, RS485-A, RS485-B) | Roller485 Lite 左/右 モータ接続コネクタ |
| **J4, J5** | サーボモータ コネクタ x2 | `B3B-XH-A(LF)(SN)` | JST | **`C144394`** | 3P スルーホール (P=2.5mm) | Extended | 3ピン (5V_SERVO, GND, SIG) | FEETECH STS3032 サーボ接続コネクタ x2 |
| **J6** | 電源入力コネクタ | `XT30PW-M30.G.Y` | Amass | **`C431092`** | 2P ライトアングル オス基板直付け | Extended | 15A 連続 / 30A ピーク, DC 500V | バッテリボードからの XT30 電源入力 |
| **J7** | センサーボード FPC コネクタ | `FPC-05F-12PH20` | XUNPU | **`C2856799`** | 12P SMD (P=0.5mm, フリップロック) | Extended | 12ピン (5V x2, GND x2, PULSE 1-4, ANALOG 1-4) | センサーボード接続用 FPC フレキシブルケーブル端子 |
| **J8** | ファン ESC コネクタ | `B3B-XH-A(LF)(SN)` | JST | **`C144394`** | 3P スルーホール (P=2.5mm) | Extended | 3ピン (V_BATT, GND, PWM) | ラジコン用 ESC 接続コネクタ (3芯 PWM) |

---

## 2. センサーボード (Sensor Board) BOM

- **基板概要**: 前後左右 4 方向の壁面距離計測用。パルス駆動 MOSFET、電流制限抵抗、受光負荷抵抗、RC フィルタを搭載。
- **実装方針**: ハイブリッド実装。SMD 部品（MOSFET、受光回路、抵抗、コンデンサ、コネクタ）は JLCPCB PCBA で全自動実装。砲弾型 IR LED / フォトトランジスタは **DNP（Do Not Populate）** 指定とし、ユーザー手はんだ実装。

| リファレンス | 品名 / 機能 | メーカー型番 | メーカー | LCSC Part # | パッケージ | 種別 | 定格 / 推奨回路定数 | 役割・機能説明 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **LED1〜LED4** | 850nm 赤外線 LED x4 | `SFH4550` | ams OSRAM | - (DigiKey: `475-1445-ND`) | 5mm 砲弾型 (Radial T-1 3/4) | **DNP (手はんだ)** | 850nm, ±3° 超狭指向角, Vf=1.5V, Ipulse=1A | 壁面測距用 パルス発光 IR LED（前後左右 4方向） |
| **Q1〜Q4** | LED パルス駆動 N-FET x4 | `AO3400A` | Alpha & Omega | **`C20917`** | SOT-23 | **Basic** | 30V 5.7A, Rds(on) < 28mΩ | IR LED パルス駆動スイッチ (約 159mA ピーク) |
| **R1〜R4** | パルス電流制限抵抗 x4 | `0805W8F220JT5E` | UNI-ROYAL | **`C17561`** | 0805 | **Basic** | 22Ω 1% 125mW | IR LED ピーク発光電流制限 ($I_{peak} \approx 159\text{mA}$) |
| **R5〜R8** | Gate 直列ダンピング抵抗 x4 | `0603WAF1000T5E` | UNI-ROYAL | **`C22775`** | 0603 | **Basic** | 100Ω 1% 100mW | パルス駆動時リンギング・高周波ノイズ抑制 |
| **R9〜R12** | Gate プルダウン抵抗 x4 | `0805W8F1002T5E` | UNI-ROYAL | **`C17414`** | 0805 | **Basic** | 10kΩ 1% 125mW | 非接続・マイコン起動時の MOSFET 誤導通防止 |
| **PT1〜PT4** | 可視光カット フォトトランジスタ x4 | `ST-1KL3A` | 光電子 (KODENSHI) | - (秋月: `I-00110`) | 3mm 砲弾型 (Radial T-1) | **DNP (手はんだ)** | ピーク 880nm, 可視光カット黒色樹脂, 30V | 壁面反射光 受光フォトトランジスタ（4方向） |
| **R13〜R16** | 受光負荷抵抗 x4 | `0603WAF1001T5E` | UNI-ROYAL | **`C21190`** | 0603 | **Basic** | 1.0kΩ 1% 100mW | フォトトランジスタ 光電流-電圧変換負荷抵抗 |
| **R17〜R20** | RC フィルタ抵抗 x4 | `0603WAF1001T5E` | UNI-ROYAL | **`C21190`** | 0603 | **Basic** | 1.0kΩ 1% 100mW | 受光アナログ信号用 RC ローパスフィルタ抵抗 |
| **C1〜C4** | RC フィルタコンデンサ x4 | `0603B103K500NT` | Fenghua | **`C57112`** | 0603 | **Basic** | 10nF 50V X7R ±10% | 外乱光高周波ノイズ遮断コンデンサ ($f_c \approx 15.9\text{kHz}$) |
| **C5, C6** | 5V デカップリングコンデンサ x2 | `CL31A226KAHNNNE` | Samsung | **`C12891`** | 1206 | **Basic** | 22µF 25V X5R ±10% x2 | パルス発光時の瞬間電圧ドロップ防止バルクコン |
| **J1** | メインボード FPC コネクタ | `FPC-05F-12PH20` | XUNPU | **`C2856799`** | 12P SMD (P=0.5mm, フリップロック) | Extended | 12ピン (5V x2, GND x2, PULSE 1-4, ANALOG 1-4) | メインボード接続用 FPC フレキシブルケーブル端子 |

---

## 3. バッテリボード (Battery Board) BOM

- **基板概要**: 18350 Li-ion デュアルセルホルダー（Keystone 1098）による 2S セル保持、逆接保護、70A 定格大電流 TO-252 FET 電源スイッチ（AOD403 単一素子）、10A SMD ヒューズ過電流保護（JFC2410-2100TS 単一素子）、XT30PW-F 出力を搭載。
- **実装方針**: ハイサイド FET、ヒューズ、LED、抵抗、XT30 コネクタ、スイッチは JLCPCB PCBA で自動実装。バッテリホルダー Keystone 1098 は 4点大型 SMD パッドで強固に表面実装。

| リファレンス | 品名 / 機能 | メーカー型番 | メーカー | LCSC Part # | パッケージ | 種別 | 定格 / 推奨回路定数 | 役割・機能説明 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **BH1** | デュアル 18350 バッテリホルダー x1 | `1098` | Keystone Electronics | DigiKey: `36-1098-ND` / `5057792` | 2x18350 SMD (Dual-Cell) | **SMD** | 18350 Li-ion 2セル用 (2S 直列結線) | 2セル一体型SMDホルダー、金フラッシュ/ニッケルメッキ端子、高耐熱ナイロン46 |
| **Q1** | 逆接保護 P-FET | `AOD403` | Alpha & Omega | **`C28969`** | TO-252 (DPAK) | Extended | -30V / -70A, Rds(on) < 6.2mΩ (typ) / 8mΩ (max) | バッテリ逆極性挿入時の超低損失逆接保護 (単一素子集約) |
| **Q2** | ハイサイド FET 電源スイッチ | `AOD403` | Alpha & Omega | **`C28969`** | TO-252 (DPAK) | Extended | -30V / -70A, Rds(on) < 6.2mΩ (typ) / 8mΩ (max) | メイン大電流電源スイッチ (並列化全廃・単一素子集約) |
| **R1** | Gate プルアップ抵抗 | `0603WAF1003T5E` | UNI-ROYAL | **`C25803`** | 0603 | **Basic** | 100kΩ 1% 100mW | スイッチ OFF 時に FET Gate を確実に Source へ吊り上げ |
| **SW1** | 電源制御スライドスイッチ | `SK12D07VG3` | SHOU HAN | **`C431547`** | スルーホール (8.7x4.4mm) | Extended | SPDT, 500mA 50V (信号電流約 84µA) | メイン電源 ON/OFF スイッチ (アーク放電・劣化ゼロ) |
| **F1** | 10A SMD ヒューズ | `JFC2410-2100TS` | Shenzhen JDT Fuse | **`C136391`** | 2410 SMD (6.1x2.5mm) | Extended | 125V, 10A 定格, スローブロー/タイムディレイ | 単一素子 10A 過電流・短絡保護ヒューズ (並列全廃) |
| **D1** | 電源 ON インジケータ LED | `KT-0805G` | Hubei KENTO | **`C2297`** | 0805 | **Basic** | Emerald Green, 5mA | 電源通電表示ランプ (緑色) |
| **R2** | LED 電流制限抵抗 | `0603WAF2001T5E` | UNI-ROYAL | **`C22975`** | 0603 | **Basic** | 2.0kΩ 1% 100mW | LED 通電電流制限 (約 3.2mA @ 8.4V) |
| **J1** | メイン電源出力コネクタ | `XT30PW-F20.G.Y` | Amass | **`C2913282`** | 2P ライトアングル メス基板直付け | Extended | 15A 連続 / 30A ピーク, DC 500V | メインボード接続用 XT30 出力ポート |

---

## 4. データシート精査に基づく重要回路定数・設計根拠

### 4.1 Murata OKL-T/6-W12N-C 出力 5.5V Trim 抵抗の精査結果
- データシート計算式:
  $$R_{trim} (\text{k}\Omega) = \frac{5.91}{V_{OUT} - 0.591}$$
- ターゲット出力 $V_{OUT} = 5.5\,\text{V}$ の場合（Positive/Negative 共通仕様）:
  $$R_{trim} = \frac{5.91}{5.5 - 0.591} = \frac{5.91}{4.909} \approx 1.2039\,\text{k}\Omega \rightarrow \mathbf{1.20\,\text{k}\Omega}$$
- E96 系列高精度抵抗（1%）の選定（JLCPCB Basic Parts 手配料 $0 無料）:
  - **$R_3 = 1.20\,\text{k}\Omega$ 1%**（UNI-ROYAL `0603WAF1201T5E`, LCSC: **`C22765`**, **JLCPCB Basic Parts**）を採用。
  - 実効出力電圧: $V_{OUT} = 0.591 + \frac{5.91}{1.20} = \mathbf{5.516\,\text{V}}$（目標 5.5V に対し誤差わずか **+0.29%**、FEETECH STS3032 サーボ推奨電圧 4.8V〜7.4V / 標準 6.0V の高トルク・高応答域に完全適合）。
  - （旧 1.33kΩ Extended Parts から、手配料無料の Basic Parts への昇格により PCBA コストも低減）。

### 4.2 OKL-T/6-W12N-C フェールセーフ・シーケンシャル起動回路（単一 FET Q1 構成）
- **仕様特性**: OKL-T/6-W12N-C（Negative Logic）の On/Off ピンは内部プルアップ（またはオープン）で OFF（>2.5V または解放）、GND 短絡（Low: <0.4V）で ON となる論理仕様。
- **回路の最適化と完全フェールセーフ動作**:
  - 旧 Positive Logic（W12P-C）では OFF を維持するために 2段インバータ（Q1, Q2, R4, R5）が必要だったが、Negative Logic（W12N-C）の採用により **単一 FET Q1 (AO3400A) ＋ プルダウン抵抗 R4 (10kΩ) のみで完全なフェールセーフが成立**。
  - Q1 Gate: `SERVO_EN`（ESP32-S3 GPIO 44）＋ R4（10kΩ プルダウン to GND）
  - Q1 Source: `GND`
  - Q1 Drain: U2 On/Off 端子直結
  - **マイコン起動前（未初期化 / Hi-Z / Low）**: Q1=OFF $\rightarrow$ On/Off 端子解放（Open） $\rightarrow$ **OKL は確実に OFF を維持**（サーボ突入電流 4A〜5A によるマイコンのブラウンアウトリセットを完全防止）。
  - **マイコン起動後（GPIO 44 = High）**: Q1=ON $\rightarrow$ On/Off 端子 GND 短絡（<0.1V） $\rightarrow$ **OKL が安全・確実に起動**。
  - **メリット**: Q2（AO3400A）および R5（10kΩ プルアップ）を完全削除。部品点数削減・コスト低減・基板実装スペース拡大を達成。

### 4.3 TI TPS5430DDAR 降圧 Buck 回路定数
- スイッチング周波数: 500kHz 固定
- 基準電圧: $V_{ref} = 1.221\,\text{V}$
- 分圧抵抗:
  $$V_{OUT} = 1.221 \times \left(1 + \frac{R_1}{R_2}\right)$$
  - $R_1 = 10.0\,\text{k}\Omega$, $R_2 = 3.24\,\text{k}\Omega$ $\rightarrow$ $V_{OUT} = 4.989\,\text{V}$（誤差 -0.2%）
- インダクタ選定: 15µH 5A（Sunltech `SLO0630H150MTT`, `C182182`）
  - リップル電流 $\Delta I_L \approx \frac{(8.4 - 5.0) \times 5.0}{8.4 \times 15\mu\text{H} \times 500\text{kHz}} \approx 0.27\,\text{A}$（定格 3A に対し極めて低リップル）
- キャッチダイオード: 3A 40V ショットキー `SS34`（`C8678`, Basic）
- ブートストラップコンデンサ: 10nF 50V（`C57112`, Basic）

### 4.4 FEETECH STS3032 1-Wire 半二重シリアル回路
- 3-pin コネクタ（5V_SERVO, GND, SIG）
- 高速トライステートバッファ `SN74LVC1G126DBVR`（`C7834`, SOT-23-5）を採用。
  - MCU TX $\rightarrow$ バッファ入力 A
  - MCU DIR（方向制御 GPIO） $\rightarrow$ バッファイネーブル OE
  - バッファ出力 Y $\rightarrow$ サーボ SIG（4.7kΩ プルアップ）
  - MCU RX $\leftarrow$ サーボ SIG
- 送信時は DIR=HIGH で TX をドライブ、受信時は DIR=LOW でハイインピーダンスとなり、サーボからの返信パケットを低ノイズで確実に受信。

### 4.5 赤外線センサ パルス駆動 & フィルタ定数
- パルス発光電流:
  $$I_{peak} = \frac{V_{CC} - V_F}{R} = \frac{5.0\,\text{V} - 1.5\,\text{V}}{22\,\Omega} \approx 159\,\text{mA}$$
  - SFH4550 の最大パルス定格（1A）に対し十分な安全マージンを持ちつつ、強力な赤外線パルスを照射。
- 受光 RC フィルタ:
  - $R = 1.0\,\text{k}\Omega$, $C = 10\,\text{nF}$
  - 遮断周波数 $f_c = \frac{1}{2 \pi \times 1000 \times 10^{-8}} \approx 15.9\,\text{kHz}$
  - 商用電源の 50Hz/60Hz や高調波、インバータノイズを大幅減衰。

### 4.6 バッテリボード 70A 単一パワー MOSFET 電源スイッチ & 保護
- P-ch MOSFET `AOD403` 単一素子集約（並列化全廃）:
  - Alpha & Omega 大電流・超低オン抵抗 TO-252 パワー MOSFET `AOD403`（LCSC: `C28969`）を採用。
  - 耐圧: $-30\,\text{V}$、連続ドレイン電流: $-70\,\text{A}$（$T_C=25^\circ\text{C}$）、パルス電流: $-140\,\text{A}$。
  - オン抵抗: $R_{DS(on)} < 6.2\,\text{m}\Omega$（typ @ $V_{GS}=-10\text{V}$）/ 最大 $8.0\,\text{m}\Omega$。
  - 10A 連続通電時の全発熱: $P = (10\,\text{A})^2 \times 0.0062\,\Omega \approx 0.62\,\text{W}$。旧 4 個並列構成（1.1W）を大幅に下回る超低損失・低発熱を実現。
  - 単一素子化により、複数 FET 間の電流アンバランスや熱暴走リスクを根本排除し、信頼性を大幅向上。
  - 逆接保護素子（Q1）にも同一の `AOD403` を採用し、部品点数の共通化と低ドロップ逆接保護（10A 通電時ドロップわずか約 0.06V）を達成。
- ゲート制御スライドスイッチ `SK12D07VG3`:
  - 100kΩ プルアップ経由で Gate を接地制御するため、スイッチ接点を流れる電流はわずか $84\,\mu\text{A}$。
- 単一 10A SMD ヒューズ `JFC2410-2100TS`（並列全廃・信頼性向上）:
  - 旧構成（5A PPTC × 2 並列）を全廃し、Shenzhen JDT Fuse 製 2410 SMD 10A タイムディレイヒューズ `JFC2410-2100TS`（LCSC: `C136391`）1個に集約。
  - 並列接続時に生じる素子個体差による電流偏りや熱的不平衡を根本排除。
  - 定格 10A 125V、タイムディレイ（スローブロー）特性により、モータ起動時の瞬間突入電流による誤溶断を防止しつつ、配線短絡事故時に高速かつ確実に遮断。

### 4.7 M5Stack CoreS3 Lite USB 接続時 理想ダイオード逆流防止回路（U5 MAX40200AUK+T）
- **問題のメカニズム**:
  - M5Stack CoreS3（CoreS3 Lite）に USB-C ケーブルを接続してファームウェア書き込みやシリアルデバッグを行う際、USB VBUS（約 5.0V〜5.2V）が CoreS3 内部の電源バスに供給され、底面 M-Bus の Pin 28（5V_IN）へ外部出力されます。
  - これがメインボードのマイコン用降圧 DC-DC コンバータ（U1: TI `TPS5430DDAR`）の出力端子（`5V_MCU`）に直結されていると、USB 側から TPS5430 出力端子へ過大電流が逆流（バックドライブ）し、DC-DC IC 内部のハイサイド/ローサイド FET や周辺パターンが過熱・焼損する重大なリスクが存在します。
- **回路対策（超低ドロップ理想ダイオード IC U5 の採用）**:
  - J1 Pin 28（`MBUS_5V_IN`）と `5V_MCU` レールの間に、超小型・超低電圧降下の理想ダイオード IC **`U5: MAX40200AUK+T`**（Analog Devices / Maxim Integrated, SOT-23-5, LCSC: **`C2649430`**）を採用。
  - 結線仕様:
    - **Pin 1 (IN) & Pin 3 (EN)**: `5V_MCU`（TPS5430 出力レール。EN を IN と同電位に接続し常時イネーブル動作）
    - **Pin 5 (OUT)**: J1 Pin 28（`MBUS_5V_IN`）
    - **Pin 2 (GND)**: `GND`
    - **Pin 4 (NC)**: 未接続（No Connect）
- **電気的特性・逆流阻止性能**:
  - **超低順方向ドロップ**: 500mA 通電時の順方向ドロップ電圧 $V_F$ は typ わずか **約 43mV**（0.043V）。従来のショットキーダイオード（SS34: 0.3V〜0.4V）に比べ電圧降下を約 1/10 に圧縮し、CoreS3 Lite にほぼ無損失（約 4.957V）で安定給電。
  - **高速逆流遮断**: USB 接続により M-Bus Pin 28（OUT 端子）が IN 端子（5V_MCU）より高電位になると、内部コンパレータが高速検知（応答時間 **1.2µs**）して内蔵 P-FET を瞬時に完全 OFF。逆阻止電流は typ **1µA 未満**（実質 0A）であり、TPS5430 へのバックドライブを完全に遮断。
- **熱計算・熱シャットダウン（TSD）マージン評価**:
  - **消費電力計算**:
    $$P = V_{drop} \times I = 0.043\,\text{V} \times 0.5\,\text{A} \approx 0.0215\,\text{W} = 21.5\,\text{mW}$$
  - **ジャンクション温度上昇**:
    SOT-23 パッケージの熱抵抗 $\theta_{JA} = 255.9^\circ\text{C/W}$ より、
    $$\Delta T_J = P \times \theta_{JA} = 0.0215\,\text{W} \times 255.9^\circ\text{C/W} \approx 5.5^\circ\text{C}$$
  - **最大ジャンクション温度 & マージン**:
    周囲環境温度の上限 $T_A = 50^\circ\text{C}$ の場合でも、
    $$T_J = T_A + \Delta T_J = 50^\circ\text{C} + 5.5^\circ\text{C} = 55.5^\circ\text{C}$$
    MAX40200 の熱シャットダウン閾値 $T_{SD} = +154^\circ\text{C}$（typ）に対し、
    $$\text{Margin} = 154^\circ\text{C} - 55.5^\circ\text{C} = \mathbf{98.5^\circ\text{C}}$$
    （1A 最大連続通電時でも $P=85\text{mW}, \Delta T_J \approx 21.8^\circ\text{C}, T_J = 71.8^\circ\text{C}$ であり、マージン $>82^\circ\text{C}$ を確保）。放熱器不要で極めて高い熱的信頼性を実現。


