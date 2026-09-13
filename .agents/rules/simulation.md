# Simulation Rules (Isaac Sim / Blender)

適用対象: `sweep_sim/`

## 技術スタック & ツール
- シミュレータ: NVIDIA Isaac Sim 4.x
- モデリング: Blender 5.2.1 LTS
- データフォーマット: USD (`upAxis = "Z"`, `metersPerUnit = 1.0`), Blend

## 設計原則
1. **単位系と座標系の統一**:
   - シミュレーション内の全モデルは Z-Up、長さ単位 1.0 = 1 meter（Isaac Sim 標準）とする。
   - コース迷路原点は南西角 `(0, 0, 0)`。
2. **物理プロパティの整合**:
   - 迷路壁・床・支柱は固定コライダー（Static Collider）とする。
   - ボールは動的剛体（Rigid Body）、質量・反発係数・転がり摩擦を設定すること。
