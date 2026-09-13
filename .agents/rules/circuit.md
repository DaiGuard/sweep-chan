# Circuit Design Rules (KiCad)

適用対象: `sweep_agent/circuit/`

## 技術スタック & MCP ツール
- CADツール: KiCad 8.x / 9.x
- MCP 連携:
  - **`kicad` (`kicad-mcp`)**: 電子回路設計を行う（回路図作成・編集、PCBレイアウト、ERC/DRC検証、製造データ出力）
  - **`jlcpcb-parts` (`jlcpcb-parts-mcp`)**: 実装できるパーツリストを入手する（JLCPCB SMTパーツ検索、在庫・型番・Basic/Extended確認）
  - **`digikey` (`digikey-mcp`)**: パーツのスペックシートを入手する（データシート取得、ピンアサイン・電気的定格の検証）

## 設計原則
1. **製造性重視 (DFM / SMT)**:
   - JLCPCB の Basic Parts / Preferred Extended Parts を優先的に選定し、実装コストと納期を圧縮すること。
   - 表面実装部品 (SMD) は手はんだおよびステンシル実装が容易なサイズ (0603 または 0805 以上、QFP/SOP/SOT系) を基本とし、過度に微細な BGA/WLCSP は避けること。
2. **電源・ノイズ対策**:
   - モータ駆動系 (`Roller485 Lite`) の電源ラインと、ロジック・センサ系 (5V, 3.3V) の電源ラインを分離し、適切なデカップリングコンデンサとバルクコンデンサを配置すること。
   - 赤外線壁センサ受光部のアナログ配線は、ノイズ源（DC-DCインダクタ、モータライン）から離し、GNDプレーンでシールドすること。
3. **安全設計**:
   - バッテリー入力部にポリスイッチ（リセッタブルヒューズ）または適切な定格のヒューズ、逆接防止ダイオード/P-ch MOSFETを設けること。
