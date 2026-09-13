# sweep_agent Circuit

`sweep_agent`（sweep-chan）搭載用カスタム電子回路・PCB 設計パッケージ（KiCad）です。

---

## 主な設計要件

1. **電源系 (Power)**:
   - 入力: 2S〜3S LiPo バッテリー (7.4V〜11.1V)
   - 降圧回路: 5V/3A 高効率スイッチングレギュレータ (DC-DC Buck: CoreS3 Lite および把持サーボ用)
   - モータ電源: バッテリー直結保護回路 (`Roller485 Lite` 駆動用)
   - 電圧監視: バッテリー残量検出用 ADC 分圧回路
2. **赤外線壁センサ系 (IR Sensors)**:
   - 前面左右・斜め前面・側面の壁検出用 赤外線 LED (IR LED) パルス駆動回路 (MOSFET / トランジスタスイッチング)
   - フォトトランジスタ/フォトダイオード受光回路 (外乱光フィルタ + ADC 入力バッファ)
3. **通信・制御インターフェース (Interfaces)**:
   - M5Stack CoreS3 Lite M-Bus / GPIO 拡張コネクタ
   - 半二重 RS485 トランシーバー (MAX3485 / SP3485 / TP8485E など, 3.3V 駆動, `Roller485 Lite` 通信用)
   - アーム開閉・投擲サーボ用 PWM コネクタ (5V, GND, Signal)
   - ステータスインジケータ LED, ブザー, タクトスイッチ

---

## 開発用 MCP ツール連携

回路設計・部品選定にあたり、以下の 3 つの MCP サーバーを活用します。

- **`kicad` (`kicad-mcp`)**: 電子回路設計を行う
  - 回路図作成・配線、フットプリント配置、配線ルーティング、ERC / DRC チェック、Gerber 出力
- **`jlcpcb-parts` (`jlcpcb-parts-mcp`)**: 実装できるパーツリストを入手する
  - JLCPCB SMT 表面実装対応部品の検索、Basic / Extended パーツ区分、在庫・型番の確認
- **`digikey` (`digikey-mcp`)**: パーツのスペックシートを入手する
  - 部品データシート（スペックシート）の取得、ピンアサイン・推奨定格・動作条件の精査

---

## ディレクトリ構成

- `libraries/`: カスタムフットプリント、回路図シンボル、3D STEP モデル
- `manufacturing/`: JLCPCB 発注用 Gerber ファイル、BOM (部品表)、CPL (実装座標データ)
- `sweep_agent_board.kicad_pro`: KiCad プロジェクトファイル
- `sweep_agent_board.kicad_sch`: KiCad 回路図ファイル
- `sweep_agent_board.kicad_pcb`: KiCad PCB レイアウトファイル
