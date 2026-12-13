# RoboSweep 2027 (`sweep-chan`)

第47回 全日本マイクロマウス大会（2027年2月20–21日 / 芝浦工業大学 厚木キャンパス）**RoboSweep** 競技向けの統合開発リポジトリです。
走行ロボット本体（`sweep-agent`）・俯瞰ビジョン（`sweep-eye`）・通信契約（`common/protocol`）・MuJoCo 統合シミュレーション（`simulation`）およびエージェント駆動開発基盤（ハーネス・グラフ・ループ）を一元管理しています。

---

## クイックスタート

```bash
# 1. 利用可能コマンド一覧を表示
make help

# 2. ツールチェーン診断（pio / uv / g++ / kicad-cli 等）
make doctor

# 3. 今すぐ着手可能なタスク（Ready Tasks）を確認
make graph-ready

# 4. 変更ファイルの影響範囲を自動判定して検証（Inner Loop）
make loop
```

---

## タスクを実行する標準ワークフロー

タスク DAG（`docs/graph/tasks.yaml`）に沿って、人間・エージェント共通で以下の手順でタスクを進めます。

### 1. 次に着手するタスクを確認・選定する
```bash
make graph-ready
```
- 依存タスク（`depends_on`）がすべて `done` になっている **Ready タスク** のみが表示されます。
- 対象タスクの完了条件（`done_criteria`）を [docs/graph/tasks.yaml](docs/graph/tasks.yaml) で確認し、着手時に `status: in_progress` へ更新します。

### 2. 作業ブランチを作成する
```bash
git switch -c feat/t004-python-env
```
> `main` ブランチへの直接コミット・マージ・`git push` は禁止（ユーザー承認必須）です。`.agents/hooks.json` の `safety-guard` により自動でガードされます。

### 3. 変更対象の影響範囲（Blast Radius）を確認する
```bash
make impact TARGET=common/protocol/
make impact TARGET=robots/sweep-agent/cad/
```
- 依存グラフ（`docs/graph/dependencies.yaml`）を辿り、影響を受ける下流コンポーネントと推奨検証スコープを確認します。

### 4. 実装 & Inner Loop 検証を回す
```bash
# 変更ファイルから必要な検証スコープだけ自動判定して実行（推奨・高速）
make loop

# リポジトリ全体を横断検証
make verify
```
- `make loop` / `make verify` は実行結果を `.agents/state/last_verify.json` に記録します。
- 失敗した場合は修正して `PASS` するまで再実行します（未検証または `FAIL` のままだと `Stop` フックの `verify-gate` が完了前に再検証を促します）。

### 5. タスク完了を記録し、グラフ図を再生成する
1. [docs/graph/tasks.yaml](docs/graph/tasks.yaml) の対象タスクを `status: done` に更新する。
2. 俯瞰ドキュメント（Mermaid 図・進捗表）を再生成し、最終検証を通す：
   ```bash
   make graph-render
   make loop
   ```
3. 次に解放された Ready タスクを確認する：
   ```bash
   make graph-ready
   ```

### 6. 作業ブランチへコミットする
```bash
git status -sb
git add <対象ファイル>
git commit -m "feat(protocol): implement 79B VisionFieldPacket and cross tests"
```
> `git push`・PR 作成・`main` ブランチへのマージは必ずレビュー・承認を経て実行してください。

---

## コマンドリファレンス

### `Makefile` 統一コマンド

| コマンド | 用途 |
| :--- | :--- |
| `make help` | 利用可能なターゲット一覧を表示 |
| `make doctor` | 開発ツール（`pio`, `uv`, `g++`, `cmake`, `ninja`, `kicad-cli` 等）の導入状況チェック |
| `make graph-ready` | 進捗サマリと、今すぐ着手可能なタスク（Ready Tasks）を表示 |
| `make graph-validate` | `docs/graph/{dependencies,tasks,workflows}.yaml` の循環依存・参照整合チェック |
| `make graph-render` | `docs/graph/README.md` の Mermaid 図と進捗テーブルを再生成 |
| `make impact TARGET=<path\|node>` | 指定パスまたはノード変更時の影響範囲と推奨検証スコープを算出 |
| `make cad-check` | `simulation/assets/{sweep-agent,sweep-eye}/` の相対シンボリックリンク（SSOT）検証 |
| `make verify` | 全スコープ（`graph`, `cad`, `protocol`, `sweep-agent`, `sweep-eye`, `simulation`, `ecad`）を一括検証 |
| `make verify-changed` | 現在の Git 変更から依存グラフ経由で必要なスコープを自動選定して検証 |
| `make loop` | `verify-changed` のエイリアス（Inner Loop の標準検証＋状態記録） |

### スコープ指定・詳細オプション（直接 CLI 実行）

```bash
# 特定スコープのみ高速検証
python3 .agents/skills/verify-workspace/scripts/verify.py --scope protocol
python3 .agents/skills/verify-workspace/scripts/verify.py --scope graph
python3 .agents/skills/verify-workspace/scripts/verify.py --scope cad
python3 .agents/skills/verify-workspace/scripts/verify.py --scope sweep-agent
python3 .agents/skills/verify-workspace/scripts/verify.py --scope sweep-eye
python3 .agents/skills/verify-workspace/scripts/verify.py --scope simulation
python3 .agents/skills/verify-workspace/scripts/verify.py --scope ecad

# 状態ファイル（.agents/state/last_verify.json）を更新せずにドライラン
python3 .agents/skills/verify-workspace/scripts/verify.py --scope all --no-state

# グラフ CLI の JSON 出力（スクリプト・自動化向け）
python3 .agents/skills/graph-ops/scripts/graph_cli.py ready --json
python3 .agents/skills/graph-ops/scripts/graph_cli.py impact common/protocol/ --json

# CAD 相対シンボリックリンク単体チェック
python3 .agents/skills/cad-to-sim/scripts/check_cad_links.py
```

### ドメイン別ビルド・テストコマンド（参考）

| 領域 | コマンド例 | 備考 |
| :--- | :--- | :--- |
| **通信契約 (`common/protocol`)** | `make verify` または `python3 .agents/skills/verify-workspace/scripts/verify.py --scope protocol` | C++17 `static_assert`（79B）＋ Python 相互バイト一致テスト |
| **FW (`robots/sweep-agent/firmware`)** | `pio run` / `pio test` | 実機書き込み `pio run -t upload` はユーザー承認必須 |
| **Python (`sweep-eye` / `simulation`)** | `uv run pytest` / `uv run ruff check` | 依存追加 `uv add` はユーザー承認必須 |
| **ECAD (`robots/*/ecad`)** | `kicad-cli sch erc --exit-code-violations <file.kicad_sch>`<br>`kicad-cli pcb drc --exit-code-violations <file.kicad_pcb>` | `verify.py --scope ecad` で一括実行可能 |

---

## エージェント（Antigravity）でタスクを実行する方法

会話の開始時、`SessionStart` フック（`.agents/hooks/session_context.py`）が現在のブランチ・変更ドメイン・Ready タスクを自動注入します。

### チャットからの実行例
- **次のタスクを自律実行する**:
  > 「`make graph-ready` の中から `T004` を `dev-loop` スキルに従って進めてください」
- **通信契約を変更する**:
  > 「`protocol-change` スキルに従って `common/protocol/` に〇〇フィールドを追加してください」
- **CAD 更新をシミュレーションへ反映する**:
  > 「`cad-to-sim` スキルに従ってエクスポートとシンボリックリンク整合を確認してください」
- **自律ワークフロー（`run_workflow`）で実装→検証リトライ→レビューを回す**:
  > 「`.agents/workflows/dev_loop_workflow.py` を使って `T101` を実行してください」
- **作業後の振り返り（Outer Loop）**:
  > 「今回のハマりどころを `harness-retro` スキルでルール・スキルへ還流してください」

### 登録済みワークスペーススキル（`.agents/skills/`）
- `dev-loop`: ブランチ作成〜実装〜検証〜コミット準備の標準ループ
- `graph-ops`: 依存グラフ・タスク DAG・ワークフローの検証・照会・可視化
- `verify-workspace`: ツール診断および横断検証ランナー
- `protocol-change`: `common/protocol/` 契約変更時の同期・影響確認手順
- `cad-to-sim`: SolidCraft CAD（SSOT）→ `simulation/assets/` 相対リンク連携手順
- `harness-retro`: 学び・再発防止策を Rules / Hooks / Skills へ還流する振り返り手順

---

## 関連ドキュメント

- **プロジェクト憲法・権限方針**: [AGENTS.md](AGENTS.md)
- **グラフ俯瞰（Mermaid 図・進捗表）**: [docs/graph/README.md](docs/graph/README.md)
- **詳細仕様書**:
  - [docs/specs/software-architecture.md](docs/specs/software-architecture.md)（共通 FW アーキテクチャ / HAL / FreeRTOS 4タスク）
  - [docs/specs/hardware-pinout.md](docs/specs/hardware-pinout.md)（ハード比較・GPIO ピン配列・禁止ピン制約）
  - [docs/specs/protocol.md](docs/specs/protocol.md)（79B `VisionFieldPacket` + CRC16 / アーム UART 115200bps）
- **ドメイン別ルール**:
  - [common/protocol/AGENTS.md](common/protocol/AGENTS.md)
  - [robots/sweep-agent/AGENTS.md](robots/sweep-agent/AGENTS.md)
  - [robots/sweep-eye/AGENTS.md](robots/sweep-eye/AGENTS.md)
  - [simulation/AGENTS.md](simulation/AGENTS.md)
