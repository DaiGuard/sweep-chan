# `sweep-agent` 手はんだ実装・一般商流手配 部品リスト（4基板統合）

JLCPCB PCBA（全4基板とも表面 `F.Cu` SMD 片面実装）から除外し、**一般商流で購入して手はんだ実装する部品**の一覧です。
数量は **ロボット 1 台分（`main-board` ×1、`battery-board` ×1、`sensor-board` ×1、`camera-board` ×1）** の実装必要数を記載しています（予備を含めた発注時は JLCPCB 最小発注枚数 5 枚等に合わせて倍率をかけてください）。

> **併せて出力している CSV**: スプレッドシートや発注管理に取り込みやすいよう、同一内容の集計 CSV を [hand-solder-bom.csv](./hand-solder-bom.csv) に出力しています。

---

## 1. 型番別 統合手配リスト（ロボット 1 台分：計 13 品種・24 点）

| # | カテゴリ | メーカー | 正式型番 (`MPN`) | 1台合計数 | 使用基板（リファレンス） | JLCPCB 取扱 | 主な購入先・販売コード | 参考 LCSC※ | 実装・選定メモ |
| :-: | :--- | :--- | :--- | :-: | :--- | :---: | :--- | :--- | :--- |
| 1 | 電源コネクタ | Amass | `XT30UPB-M` | **2** | `main-board` (`J1`), `battery-board` (`J1`) | あり | DigiKey / マルツオンライン / Amazon | `C428721` | 基板縦置きオス THT（P=5.0mm, 15A） |
| 2 | コネクタ (2.5mm) | JST | `B2B-XH-A(LF)(SN)` | **2** | `main-board` (`J3, J4`) | あり | **秋月電子 (`112247`)** / DigiKey / マルツ | `C158012` | JST XH 2P トップ型（縦）THT（Roller485 電源） |
| 3 | コネクタ (2.5mm) | JST | `B3B-XH-A(LF)(SN)` | **2** | `main-board` (`J8, J9`) | あり | **秋月電子 (`112248`)** / DigiKey / マルツ | `C144394` | JST XH 3P トップ型（縦）THT（STS3032 サーボ） |
| 4 | コネクタ (1.5mm) | JST | `B3B-ZR(LF)(SN)` | **2** | `main-board` (`J6, J7`) | あり | **DigiKey / マルツオンライン** | `C158001` | JST ZH 3P トップ型（縦）THT（Roller485 I2C） |
| 5 | コネクタ (1.5mm) | JST | `B4B-ZR(LF)(SN)` | **1** | `main-board` (`J10`) | あり | **DigiKey / マルツオンライン** | `C157997` | JST ZH 4P トップ型（縦）THT（カメラ UART） |
| 6 | コネクタ (1.5mm) | JST | `S4B-ZR(LF)(SN)` | **1** | `camera-board` (`J1`) | あり | **DigiKey / マルツオンライン** | `C157924` | JST ZH 4P サイド型（L型横）THT（メイン基板接続） |
| 7 | コネクタ (1.5mm) | JST | `B7B-ZR(LF)(SN)` | **1** | `main-board` (`J11`) | あり | **DigiKey / マルツオンライン** | `C157978` | JST ZH 7P トップ型（縦）THT（壁センサ接続） |
| 8 | コネクタ (1.5mm) | JST | `S7B-ZR(LF)(SN)` | **1** | `sensor-board` (`J1`) | あり | **DigiKey / マルツオンライン** | `C5306723` | JST ZH 7P サイド型（L型横）THT（メイン基板接続） |
| 9 | M-Bus ヘッダ | M5Stack / Samtec | `M5STACK-A001`（代替: `TSM-115-02-L-DV`） | **1** | `main-board` (`J5`) | **該当なし** | **スイッチサイエンス / マルツ / DigiKey** | — | **裏面 `B.Cu`** 2×15 P2.54mm SMD **ショートピンヘッダ** |
| 10 | 電池ホルダ | Keystone Electronics | `1098` | **1** | `battery-board` (`BT1`) | **取扱なし** | **DigiKey (`36-1098-ND`)** / Mouser / マルツ (`M1025-6195`) | — | **裏面 `B.Cu`** 18350×2 ホルダ（SMDタブを90°曲げて長穴 THT 実装） |
| 11 | 赤外線 LED | OptoSupply | `OSI5FU3A11C` | **4** | `sensor-board` (`D1, D2, D3, D4`) | **取扱なし** | **秋月電子 (`104313`)** | — | φ3mm 940nm IR LED（リードを高さ Z=2.0mm で水平90°曲げ THT 実装） |
| 12 | フォトトランジスタ | Para Light | `L-31ROPT1C` | **4** | `sensor-board` (`Q5, Q6, Q7, Q8`) | **取扱なし** | **秋月電子 (`104213`)** | — | φ3mm 940nm フォトトランジスタ（リードを高さ Z=2.0mm で水平90°曲げ THT 実装） |
| 13 | ピンソケット | 汎用 / 秋月 / Samtec | `PinSocket_1x07_P2.54mm_Short` | **2** | `camera-board` (`J2, J3`) | **低背指定なし** | **秋月電子（ロープロファイルピンソケット）** / DigiKey / スイッチサイエンス | — | 2.54mm 1×7P 低背ピンソケット（高さ H=3.5〜5.0mm、Seeed XIAO ESP32S3 Sense 搭載用） |

> ※ **集計補足**: 上表は全 **13 品種・24 点** です。「参考 LCSC」列に記載があるコネクタ類は、LCSC（部品通販）で単体購入して手はんだすることも可能です（KiCad 回路図・PCB 上からは PCBA 誤発注防止のため `LCSC` フィールドを削除しています）。

---

## 2. 基板別 手はんだ実装チェックリスト

### 2.1 `main-board`（計 10 点）
- [ ] `J5`（**裏面 `B.Cu`** / SMD）: `M5STACK-A001` オス側（または `TSM-115-02-L-DV` 2×15 P2.54mm ショートピンヘッダ）— CoreS3 Lite 嵌合高さに合わせ裏面へ手はんだ
- [ ] `J1`（表面 `F.Cu` / THT）: `XT30UPB-M`（`VBAT` 入力、Pin1=`GND(-)` / Pin2=`+BATT(+)` の向き確認）
- [ ] `J3, J4`（表面 `F.Cu` / THT）: `B2B-XH-A(LF)(SN)` ×2（左右 Roller485 Lite 電源）
- [ ] `J8, J9`（表面 `F.Cu` / THT）: `B3B-XH-A(LF)(SN)` ×2（FEETECH STS3032 サーボ ×2）
- [ ] `J6, J7`（表面 `F.Cu` / THT）: `B3B-ZR(LF)(SN)` ×2（左右 Roller485 Lite 独立 I2C）
- [ ] `J10`（表面 `F.Cu` / THT）: `B4B-ZR(LF)(SN)` ×1（`camera-board` UART）
- [ ] `J11`（表面 `F.Cu` / THT）: `B7B-ZR(LF)(SN)` ×1（`sensor-board` I/F）
- *(手配不要の真の未実装予備)*: `R14, R15`（`4.7k` 0603 — Port A 外部 I2C 予備プルアップ。通常は未実装のまま使用、必要時のみ実装）

### 2.2 `battery-board`（計 2 点）
- [ ] `BT1`（**裏面 `B.Cu`** / THT）: `Keystone 1098` ×1 — 本来 SMT 用の両端タブを 90° 折り曲げて基板長穴 PTH に貫通させ、裏面配置・表面からはんだ付け（48×37mm 基板寸法に収容するため）
- [ ] `J1`（表面 `F.Cu` / THT）: `XT30UPB-M` ×1（`VBAT` 出力、Pin1=`GND(-)` / Pin2=`+BATT(+)`）

### 2.3 `sensor-board`（計 9 点）
- [ ] `D1, D2, D3, D4`（表面 `F.Cu` / THT）: `OSI5FU3A11C` ×4（左前・左・右・右前 IR LED、基板面から中心高さ Z=2.0mm で外向き水平曲げ、アノード/カソード極性注意）
- [ ] `Q5, Q6, Q7, Q8`（表面 `F.Cu` / THT）: `L-31ROPT1C` ×4（左前・左・右・右前 フォトトランジスタ、基板面から中心高さ Z=2.0mm で外向き水平曲げ、コレクタ/エミッタ極性注意）
- [ ] `J1`（表面 `F.Cu` / THT）: `S7B-ZR(LF)(SN)` ×1（L型横向き JST ZH 7P）

### 2.4 `camera-board`（計 3 点）
- [ ] `J2, J3`（表面 `F.Cu` / THT）: 2.54mm 1×7P ロープロファイルピンソケット ×2（Seeed XIAO ESP32S3 Sense を差し込んだ状態で垂直を出してはんだ付けすると傾きを防止できます）
- [ ] `J1`（表面 `F.Cu` / THT）: `S4B-ZR(LF)(SN)` ×1（L型横向き JST ZH 4P）

---

## 3. （参考）基板外で別途必要な嵌合ハーネス・モジュール類

基板上のフットプリント部品ではありませんが、一般商流での一括手配時に忘れやすい関連部品です。

- **メインマイコン / サブマイコン / アクチュエータ**:
  - `M5Stack CoreS3 Lite` ×1（`main-board` `J5` にスタック）
  - `Seeed Studio XIAO ESP32S3 Sense` ×1（`camera-board` `J2/J3` に装着）
  - `M5Stack Roller485 Lite` ×2、`FEETECH STS3032` ×2、`18350` Li-ion セル ×2
- **ワイヤーハーネス側コネクタハウジング・プラグ**:
  - `XT30U-F`（メスプラグ）×2（`battery-board` `J1` ↔ `main-board` `J1` 接続ケーブル両端用）
  - JST XH ハウジング `XHP-2` ×2、`XHP-3` ×2 ＋ コンタクト `BXH-001T-P0.6`
  - JST ZH ハウジング `ZHR-3` ×2、`ZHR-4` ×2（メイン↔カメラ両端）、`ZHR-7` ×2（メイン↔センサ両端）＋ コンタクト `SZH-002T-P0.5`（または市販両端 ZH ハーネス ※ピン配列ストレート/クロス要確認）
