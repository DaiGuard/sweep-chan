---
name: harness-retro
description: >-
  Outer-loop retrospective workflow for feeding lessons learned, recurring
  failures, and newly discovered invariants back into .agents/ (Rules, Hooks,
  Skills) and docs/specs/. Use after completing a milestone, resolving a
  tricky bug, or correcting an agent mistake.
---

# `harness-retro` — ハーネス振り返り・知識還流（Outer Loop）

開発中に見つけた罠・手戻り・暗黙の前提を、人間やエージェントの記憶に留めずリポジトリのハーネスへ還元する手順。

## Steps

1. **振り返り対象の抽出**
   以下の観点で今回の作業から改善ポイントを1〜3個に絞る：
   - エージェントが誤解した仕様・前提・ディレクトリ構造
   - 何度も手戻りが発生したビルド/テスト手順やコマンドオプション
   - 機械的に防げたはずのミス（禁止ピン使用、リンク切れ、片側更新など）

2. **還流先の振り分け（肥大化防止ルール）**
   すべてをルート `AGENTS.md` に書かず、性質に応じて適切な場所へ配置する：

   | 学びの種類 | 還流先 | 注意点 |
   | :--- | :--- | :--- |
   | プロジェクト共通の憲法・権限 | ルート `AGENTS.md` | 1ファイル 24 KB 上限あり。常に簡潔に保つ |
   | 特定領域で必ず守る不変条件 | 各ドメインの `AGENTS.md` | 箇条書きで端的に記載 |
   | 機械的に検知・ブロックできる制約 | `.agents/hooks.json` & `.agents/hooks/*.py` | テスト用模擬 JSON で必ず検証する |
   | 複数ステップの定型作業手順 | `.agents/skills/<name>/SKILL.md` | 詳細リファレンスは `references/` に分離 |
   | ハード・プロトコル等の仕様更新 | `docs/specs/*.md` | 一次ソース（Google Drive 等）との整合を明記 |

3. **最小差分で反映・検証**
   - 既存のルールやフックと重複・矛盾していないか確認して編集する。
   - ルート `AGENTS.md` を編集した場合はサイズを確認する（`wc -c AGENTS.md` で 24,000 bytes 未満かつ十分な余裕を維持）。
   - `.agents/hooks/` を編集した場合は、模擬 JSON ペイロードで全分岐が正常動作し strict protojson 形式を満たすことを確認する。
   - 変更内容と「次から何を防げるか」を簡潔にまとめてユーザーへ共有する。
