# Hardware & Mechanical Design Rules (Fusion 360)

適用対象: `sweep_agent/hardware/`, `sweep_eye/hardware/`

## 技術スタック & ツール
- CADツール: Autodesk Fusion 360
- MCP 連携: `fusion-mcp`
- 3Dプリンタ出力: FDM / 光造形 (SLA)

## 設計原則
1. **造形公差 & 締結設計**:
   - 嵌合部・軸受部は 0.2mm〜0.3mm のクリアランスを見込むこと。
   - ネジ止め部はインサートナット（M2, M2.5, M3）またはナットポケットを前提とし、PLA/PETG タッピング直止めによる破断を防ぐこと。
2. **重心 & バランス**:
   - 走行安定性と加減速時のピッチング抑制のため、重い LiPo バッテリーは車軸近傍の最下部に配置し、低重心化を図ること。
3. **エクスポート & 管理**:
   - 3Dプリントパーツは `exports/stl/` に部品単位で出力すること。
   - アセンブリ全体および主要サブユニットは `exports/step/` に STEP AP214/AP242 形式で保存すること。
