---
name: graph-ops
description: >-
  Queries, validates, and renders the RoboSweep 2027 dependency graph, task
  DAG, and workflow blueprints under docs/graph/. Use to pick the next ready
  task, compute change blast radius (impact analysis), validate graph integrity,
  or regenerate docs/graph/README.md.
---

# `graph-ops` — 依存グラフ・タスクDAG・ワークフロー操作

`docs/graph/` に定義された3つのグラフ（`dependencies.yaml`, `tasks.yaml`, `workflows.yaml`）を機械検証・照会・可視化するための手順。

## Commands

付属スクリプト [graph_cli.py](./scripts/graph_cli.py) を使用する。

1. **グラフ整合性検証（循環依存・未定義参照・パス・スキル参照）**
   ```bash
   python3 .agents/skills/graph-ops/scripts/graph_cli.py validate
   ```

2. **今すぐ着手可能なタスク（Ready Tasks）の確認**
   ```bash
   python3 .agents/skills/graph-ops/scripts/graph_cli.py ready
   ```
   - `status: todo` かつすべての `depends_on` が `done` のタスクのみ抽出する。
   - タスク着手時は `docs/graph/tasks.yaml` の対象タスクを `in_progress` に、完了条件（`done_criteria`）を満たしたら `done` に更新する。

3. **変更時の影響範囲（Blast Radius）と必須検証スコープの算出**
   ```bash
   python3 .agents/skills/graph-ops/scripts/graph_cli.py impact common/protocol/
   python3 .agents/skills/graph-ops/scripts/graph_cli.py impact cad_sweep_agent
   ```
   - パスまたはノード ID から下流の依存ノードをすべて辿り、実行すべき `verify.py --scope` を提案する。

4. **可視化ドキュメント（`docs/graph/README.md`）の再生成**
   ```bash
   python3 .agents/skills/graph-ops/scripts/graph_cli.py render
   ```
   - `docs/graph/*.yaml` を更新したら必ず `validate` と `render` を実行し、Mermaid 図と進捗表を最新に保つ。
