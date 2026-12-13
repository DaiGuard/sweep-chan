# RoboSweep 2027 (`sweep-chan`) プロジェクト憲法・開発ガイド

> **参照元**: Google Drive `Public/RoboSweep2027/`
> - `ロボスイープ競技 共通ソフトウェアアーキテクチャ構想.pptx`
> - `システム構成比較.pptx` / `システム構成比較_20261202追記鈴木.pptx` (.pdf)
> - `ピン配列一覧.xlsx`
> - `RoboSweep チームビルディング・開発環境・通信プロトコル検討.docx`

---

## 1. プロジェクト概要・競技情報

- **対象競技**: RoboSweep（自律分散協調ロボット競技）
- **目標大会**: 第47回 全日本マイクロマウス大会（2027年2月20–21日 / 芝浦工業大学 厚木キャンパス / 主催: 公益財団法人ニューテクノロジー振興財団）
- **競技内容**:
  - **フィールド**: 16×8 マスの迷路コース
  - **ミッション**: フィールド内に配置された黄色ボール（φ70mm）を発見・把持/回収し、相手陣地へ投擲・射出する。
- **システム全体構成**:
  1. **ビジョン俯瞰システム（`sweep-eye`）**: 天井カメラでコース全体を撮影し、迷路形状・全ボール位置・ロボット位置姿勢（ArUco複数マーカー）を検知・配信。
  2. **走行ロボット本体（`sweep-agent`）**: 受信した迷路・ボール情報を元に経路計算を行い、壁検知センサ・自己位置推定を用いて迷路内を自律走行。
  3. **射出・回収（ロボアーム）部**: ボールを物理的に把持・回収し、相手陣地へ投擲・射出する。
- **チーム体制（検討書ベース）**:
  - 統括・走行ロボット本体開発: `@Dai_Guard`
  - ビジョン俯瞰システム: `@blink_led33`
  - ロボアーム開発: `@gde_tualet`

---

## 2. 仕様書・ドメイン別ルール地図

詳細仕様はコンテキスト最適化のため `docs/specs/` に分離している。該当領域の作業時は、必ず対応する仕様書およびドメイン別 `AGENTS.md` を参照すること。

### 2.1 詳細仕様書（オンデマンド参照）

| ドキュメント | 内容 |
| :--- | :--- |
| `docs/specs/software-architecture.md` | 共通FWアーキテクチャ（HAL / Factory / 3ターゲット切替 / FreeRTOS 4タスク設計） |
| `docs/specs/hardware-pinout.md` | 自機A（CoreS3 Lite）/ 他機B（DevKitC-32E）のハード構成比較・GPIOピン配列・禁止ピン制約 |
| `docs/specs/protocol.md` | `VisionFieldPacket`（79 Bytes + CRC16）・ArUco Board・アーム UART（115200 bps）仕様 |
| `docs/graph/` | 契約・アセット依存グラフ（`dependencies.yaml`）、マイルストーン別タスク DAG（`tasks.yaml`）、ワークフロー定義（`workflows.yaml`）、自動生成俯瞰図（`README.md`） |

### 2.2 ドメイン別ルール（該当ディレクトリで自動適用）

| ファイル | 主な適用対象・不変条件 |
| :--- | :--- |
| `common/protocol/AGENTS.md` | 契約駆動・C/Python 同時更新・79B 固定長 & CRC16 整合・影響先確認 |
| `robots/sweep-agent/AGENTS.md` | `robot_core` への `#ifdef` 禁止・HAL 境界・PlatformIO/ESP-IDF・GPIO/I2C 制約・CAD SSOT |
| `robots/sweep-eye/AGENTS.md` | `uv` Python 環境・`VisionFieldPacket` 準拠・実カメラ/シム共通パイプライン・CAD SSOT |
| `simulation/AGENTS.md` | CAD 相対シンボリックリンク維持・MuJoCo モデル/ブリッジ/シナリオ責務分離・定量評価 |

---

## 3. 開発方針・リポジトリ構成

- **契約駆動開発（Contract-First）**: 通信プロトコル・データ型・I/F定義は `common/protocol/` で一元管理し、変更時は PR と他パートメンバーのレビューを必須とする。
- **ツールチェーン基本方針**:
  - Firmware は **PlatformIO（`pio`）** をベースとし、必要に応じて ESP-IDF（`idf.py`）および QEMU シミュレーションを追加・併用する。
  - Python（ビジョン・シミュレーション・検証スクリプト）は **`uv`** で管理する。
  - ECAD 検証は `kicad-cli`、MCAD は SolidCraft（`.sc` / `.step` / `.stl`）を使用する。
- **モック・シミュレーション中心の検証**: 実機不在時もビジョンモック・アームモック・ホスト単体テスト・QEMU・MuJoCo 統合テスト（`simulation/`）で単体・結合テストを先行実施する。
- **CAD モデル・アセットの単一ソース管理（Single Source of Truth）**:
  - **ロボット CAD 実体**: 各ロボット（`sweep-agent`, `sweep-eye`）の SolidCraft ネイティブデータ（`.sc`）および出力ファイル（`export/*.step`, `export/*.stl`）の実体は **`robots/<robot>/cad/`** に配置する。
  - **フィールド CAD 実体**: 競技フィールド（`field`）の実体は **`simulation/assets/field/`** に配置する。
  - **シミュレーション連携**: `simulation/assets/sweep-agent/` および `simulation/assets/sweep-eye/` には実体を複製せず、`robots/<robot>/cad/` 配下の実体ファイルへの**相対シンボリックリンク**を張って連動させる。
- **リポジトリディレクトリ構成**:
  ```text
  sweep-chan/
  ├── README.md
  ├── .gitignore
  ├── AGENTS.md                       # 本ファイル（プロジェクト憲法・地図・権限方針）
  ├── .agents/                        # エージェントハーネス（hooks.json / skills/ 等）
  ├── docs/
  │   ├── specs/                      # 詳細仕様書（software-architecture / hardware-pinout / protocol）
  │   └── graph/                      # 依存グラフ・タスクDAG・ワークフロー定義 (YAML + README.md)
  │
  ├── robots/
  │   ├── sweep-agent/                # 自律移動・回収/射出ロボット（AGENTS.md あり）
  │   │   ├── cad/                    # SolidCraft 実体 (.sc) & export/ (.step / .stl)
  │   │   ├── ecad/                   # KiCad 回路図・PCBデータ
  │   │   └── firmware/               # PlatformIO / ESP-IDF プロジェクト
  │   │
  │   └── sweep-eye/                  # 俯瞰カメラ・ビジョンシステム（AGENTS.md あり）
  │       ├── cad/                    # カメラマウント・筐体の SolidCraft 実体 (.sc) & export/
  │       ├── ecad/                   # 照明・電源・センサ基板等の KiCad データ（必要な場合）
  │       └── firmware/               # 画像認識・自己位置/ボール検出コード（Python / C++）
  │
  ├── common/
  │   └── protocol/                   # 通信パケット・コマンド定義の単一ソース（AGENTS.md あり）
  │
  └── simulation/                     # MuJoCo 統合テスト環境（AGENTS.md あり）
      ├── assets/                     # メッシュ・モデル参照（ロボットは相対シンボリックリンク）
      │   ├── sweep-agent/            # -> ../../../robots/sweep-agent/cad/ への相対リンク
      │   ├── sweep-eye/              # -> ../../../robots/sweep-eye/cad/ への相対リンク
      │   └── field/                  # 競技フィールド・ボール・壁の実体 (.sc, export/)
      ├── models/                     # MJCF定義 (sweep-agent.xml / sweep-eye.xml / field_scene.xml)
      ├── bridge/                     # sim_camera_server.py / sim_mcu_bridge.py
      └── scenarios/                  # テストシナリオ実行スクリプト
  ```

---

## 4. エージェント権限・パーミッション運用方針

開発を自律的かつ安全に進めるため、エージェントの操作権限を以下の通り定義する。

### 4.1 許可なしで実行してよい操作（事前承認済み）

1. **参照専用コマンドの実行**
   - `ls`, `cat`, `find`, `grep`, `rg`, `head`, `tail`, `wc`, `tree`, `pwd`, `which`, `git status`, `git diff`, `git log`, `git branch` など、ファイルや環境の状態を変更しない読み取り専用コマンド。
2. **Google Drive `RoboSweep2027` フォルダ内での作業**
   - 対象: [RoboSweep2027](https://drive.google.com/drive/folders/1oO66IAt6u8Ne5318agwf5vyjl2rjV8c3)（Folder ID: `1oO66IAt6u8Ne5318agwf5vyjl2rjV8c3`）
   - 同フォルダ配下におけるファイルの閲覧・作成・編集・更新・整理・移動・エクスポート等の作業。
   - ※ 安全のため、ファイルの完全削除および共有権限（パーミッション）の変更はユーザー承認を要する。
3. **ワークスペース内のファイル操作**
   - 本リポジトリ（`sweep-chan` 配下）におけるソースコード・設定ファイル・ドキュメントの作成・編集・移動・リネーム。
4. **ビルド・テスト・シミュレーション・静的解析の実行**
   - `pio run`, `pio test`, `idf.py build`, `idf.py set-target`, QEMU シミュレーション実行、`uv run pytest`, `cmake`, `ctest`, `kicad-cli`（ERC/DRC チェック）、リンタ・フォーマッタ（`clang-format`, `ruff` 等）などのローカル検証コマンド。
5. **ローカル Git 操作（作業ブランチ上）**
   - 作業ブランチの作成・切替（`git switch -c` / `git checkout -b`）、`git add`、`git commit` などのローカル変更記録。
   - **制約**: `main` ブランチへのマージ・直接コミットはローカル・リモートを問わず事前承認対象外（必ずユーザー承認を取得すること）。
6. **ECAD / MCAD 向け MCP ツールの実行（本プロジェクト限定）**
   - 対象サーバー: `kicad`, `digikey`, `jlcpcb-parts`, `solidcraft`, `solidcraft-live`
   - Antigravity は外部 MCP ツールをデフォルト `ask`（毎回確認）として扱うため、特にツール数が多い `kicad`（233 ツール）等で都度確認が発生する。
   - **推奨クライアント設定**: Antigravity の **Settings > Projects > `sweep-chan` > Permission Grants**（Allow リスト）に以下を登録する（`cad_cad` は都度確認のまま維持）。
     - `mcp(kicad/*)`
     - `mcp(digikey/*)`
     - `mcp(jlcpcb-parts/*)`
     - `mcp(solidcraft/*)`
     - `mcp(solidcraft-live/*)`
   - **制約**: MCP 経由であっても、本リポジトリ（`sweep-chan`）外のファイル書き換えや、`simulation/assets/sweep-agent/`・`simulation/assets/sweep-eye/` への直接書き込み（CAD SSOT 違反）は禁止とする。

### 4.2 必ずユーザー承認が必要な操作

以下の操作を実行する前には、必ずユーザーに内容を確認し明示的な承認を得ること。

- **`main` ブランチへのマージ・直接反映**: `main` ブランチへの直接 `git commit` / `git merge` / `git rebase` / PR マージ / 直接 `git push`（いかなる場合もユーザー承認必須）。
- **リモートリポジトリ・外部公開操作**: `git push`、PR 作成・マージ、`RoboSweep2027` フォルダ外の Google Drive に対する変更・共有設定変更。
- **パッケージ・依存関係の導入**: `uv add`、`pip install`、`pio pkg install`、`idf.py add-dependency`、`apt`、`sudo` など、環境や依存構成を変更する操作。
- **実機ハードウェアに関わる操作**: `pio run -t upload`、`idf.py flash` 等の実機マイコンへの書き込み、実機アクチュエータを駆動するコマンド。
- **破壊的・広範囲な操作**: `rm -rf` 等による大規模削除、`git reset --hard` / `git push --force` 等の履歴破壊操作、ワークスペース外（`sweep-chan` 以外）のファイル作成・編集・削除、Google Drive ファイルの完全削除。
