---
name: dev-loop
description: >-
  Standard autonomous development loop for RoboSweep 2027 (sweep-chan).
  Use when implementing features, fixing bugs, or refactoring across firmware,
  vision, protocol, or simulation from branch setup through verification and
  commit preparation.
---

# `dev-loop` — 標準自律開発ループ

作業ブランチ作成から実装・自動検証（Inner Loop）・コミット準備までを一貫して進める標準手順。

## Steps

1. **コンテキストとブランチの確認**
   - `git status -sb` で現在のブランチと差分を確認する。
   - `main` ブランチにいる場合は、作業開始前に作業ブランチを作成する（例: `git switch -c feat/<topic>` または `fix/<topic>`）。`main` への直接コミット・マージは禁止（要ユーザー承認）。
   - 変更対象に対応するドキュメントを確認する：
     - 該当ディレクトリの `AGENTS.md`（`common/protocol/`, `robots/sweep-agent/`, `robots/sweep-eye/`, `simulation/`）
     - 関連仕様書（`docs/specs/software-architecture.md`, `hardware-pinout.md`, `protocol.md`）
     - `docs/graph/` が存在する場合は依存先・タスク定義を確認

2. **最小単位での設計・実装**
   - 契約（`common/protocol/`）を跨ぐ変更がある場合は、先に `protocol-change` スキルに従う。
   - ハードウェア機構・筐体 CAD（`robots/*/cad/`, `simulation/assets/field/`）を設計・編集する場合は、`solidcraft-cad` スキルで SolidCraft 設計・数値検証・SSOT エクスポートを行い、続けて `cad-to-sim` スキルで相対シンボリックリンクと MuJoCo 整合を確認する。
   - 不変条件（`robot_core` への `#ifdef` 禁止、GPIO 禁止ピン、`uv` 環境、79B パケット固定長など）を守って実装する。

3. **Inner Loop（自動検証・修正サイクル）**
   - `verify-workspace` スキルの検証スクリプトを実行し、変更スコープのビルド・テスト・整合性チェックを通す：
     ```bash
     python3 .agents/skills/verify-workspace/scripts/verify.py --scope all
     ```
   - 失敗した場合はエラー原因を特定して修正し、Pass するまで繰り返す。
   - 実機書き込み（`pio run -t upload` / `idf.py flash`）や依存追加（`uv add` / `pio pkg install`）が必要な場合は必ず事前にユーザー承認を得る。

4. **差分レビューとコミット準備**
   - `git diff` / `git status` で意図しないファイル（ロックファイル・生成物等）が混入していないか確認する。
   - 作業ブランチ上で分かりやすい単位に `git add` / `git commit` する。
   - `git push`・PR 作成・`main` マージは必ずユーザーへ報告し明示的な承認を得る。
   - ハマりどころや新しい規約が生まれた場合は、`harness-retro` スキルでルール・スキルへ還流する。
