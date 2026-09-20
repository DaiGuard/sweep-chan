# Technical Documentation & Specification Rules

適用対象: `docs/`, `sweep_agent/circuit/BOM_REPORT.md`, 技術ドキュメント全般

## 連携 MCP ツール
- **`digikey` (`digikey-mcp`)**: データシート本文、絶対最大定格、推奨外付け定数、パッケージ寸法の取得
- **`jlcpcb-parts` (`jlcpcb-parts-mcp`)**: LCSC Part #、Basic/Extended 区分、在庫状況の確認

## 役割と原則
1. **スペック抽出の構造化**:
   - データシート（DigiKey, LCSC等）からの抽出結果は、ピンアサイン、絶対最大定格、推奨外付け定数を Markdown 表または JSON 形式で簡潔に出力すること。
   - 不要な解説や装飾を排除し、回路・ファームウェア設計エージェントがプロンプトで即座に参照できる高密度なテキスト形式にすること。
2. **BOM レポートの完全性**:
   - `BOM_REPORT.md` は、リファレンス、品名、型番、メーカー、LCSC Part #、パッケージ、種別（Basic/Extended/DNP）、定格定数、役割説明の列を保持すること。
   - JLCPCB Basic Parts を優先選定した理由や、DigiKey データシートへの参照リンクを記載すること。
3. **ハーネス製造指示書の視認性**:
   - 電線切断長、ストリップ長、コネクタ型番、コンタクトピン型番、ピン配列表、カラーコード（AWG / 色）を明瞭な表形式で記載し、誤配線防止チェックリストを含めること。
