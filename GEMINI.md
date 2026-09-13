## プロジェクト概要

[RoboSweep](https://ntf.or.jp/robosweep/)競技に参加するロボット（sweep-chan）を作成するプロジェクト。
本競技では、コース上を自律走行するロボットを「**エージェント（sweep_agent）**」、上空からフィールド全体を撮影・認識するシステムを「**ビジョン俯瞰システム（sweep_eye）**」と呼びます。

エージェント（sweep-chan）はボディー部、走行部、アーム部、バッテリ部に分かれている。

ボディー部には **`M5Stack CoreS3 Lite`** を搭載しており、内蔵カメラとIMUと、走行部に搭載した **`Roller485 Lite`**のエンコーダを使用して自己位置推定を行う。
さらに、ボディー部の内蔵カメラで黄色ボールの検出を行い、アーム部でボールを把持する。
迷路走行中に壁があるかどうかは、ボディー部下部に搭載した赤外線LEDと赤外線フォトレジスタで行う。

動作シーケンスは以下になります。

1. ボール探索

    地図を知らない状態で、迷路帖を走り回り、マッピングを行いながらボール探索を行う

2. ボールクランプ

    カメラで検出したボール位置をフィードバックしながら位置を合わせ、アーム部でボールをクランプします。

3. ボール運搬

    アーム部でボールを把持したままエージェントで走行し、敵陣手前まで運搬する。

4. ボールアンクランプ

    敵陣手前に移動後、敵陣の方向を向いてボールをアンクランプする。それにより、ボールを敵陣に投げ込みます。

エージェントはESP32-S3を搭載しており、開発中はLinux Targetとしてビルドしたプログラムをシミュレータ(NVIDIA Isaac Sim)と連携させてデバック作業を行う。

## 技術スタック

- エージェント制御（sweep_agent）： ESP-IDF (C++17/20, M5Stack CoreS3 Lite)
- ビジョン俯瞰システム（sweep_eye）： Python 3.10+ (Raspberry Pi 4, OpenCV, Arducam 8MP IMX219 175° Ultra Wide Angle)
- 通信プロトコル（sweep_common）： WiFi (UDP + MessagePack + CRC-16-CCITT)
- シミュレーション環境（sweep_sim）： NVIDIA Isaac Sim + Blender 5.2.1 LTS
- モデリングツール： Blender 5.2.1 LTS + Blender MCP Server
- 機械設計： Fusion360 + Fusion MCP Server
- 電子回路設計： KiCad + KiCad MCP Server
- 電子部品検索： JLCPCB Parts + JLCPCB Parts MCP
- 電子部品情報収集： DigiKey + DigiKey MCP
- テストツール関係： Python / pytest

## MCPサーバの利用方針

- **Blender MCP**: シミュレーションで使用するコースや環境、エージェント（sweep_agent）およびビジョン俯瞰システム（sweep_eye）のモデルをUSDで作成する。
- **Fusion360 MCP (`fusion-mcp`)**: エージェント等の機構構造を確認したい、かんたんな編集を行う
- **KiCad MCP (`kicad`)**: 電子回路設計を行う（回路図作成・編集、PCBレイアウト、DRC/ERC検証、製造データ出力）
- **JLCPCB Parts MCP (`jlcpcb-parts`)**: 実装できるパーツリストを入手する（JLCPCB SMTパーツ検索、在庫・型番・Basic/Extended区分確認）
- **DigiKey MCP (`digikey`)**: パーツのスペックシートを入手する（データシート取得、ピンアサイン・電気的定格の検証）

## コーディング規約 & スタイル

- C++スタイルガイド： Google C++ Style Guide
- Pythonスタイルガイド： Google Python Style Guide
- フォルダ構成
    ```tree
    sweep-chan
    ├── GEMINI.md
    ├── .agents/                    // AIエージェント設定・ルール
    │   ├── mcp_config.json         // MCPサーバー設定
    │   └── rules/                  // サブエージェント用ドメインルール
    ├── sweep_common/               // 共通仕様・通信プロトコル
    │   ├── protocol/               // C++ / Python パケット定義・CRC-16
    │   └── docs/                   // コース規格・競技仕様
    ├── sweep_agent/                // エージェントロボット一式
    │   ├── firmware/               // ESP-IDF 制御ファームウェア (C++)
    │   ├── circuit/                // KiCad 電子回路・基板設計
    │   └── hardware/               // Fusion360 機構・シャーシ設計 (STEP, STL)
    ├── sweep_eye/                  // ビジョン俯瞰システム一式
    │   ├── software/               // Raspberry Pi 4 俯瞰画像認識 (Python)
    │   └── hardware/               // Fusion360 カメラ支持スタンド・治具設計
    └── sweep_sim/                  // シミュレーション環境 (Isaac Sim / Blender)
        ├── pyproject.toml
        ├── .python-version
        ├── models/
        └── src/sweep_sim/
    ```

## 開発・実行コマンド

- Python依存関係インストール： uv add <package name>
- Python実行： uv run <python script>

## 重要な制約事項（エージェントへの禁止・確認事項）

- **外部ライブラリの追加**: 新しい `uv` パッケージを追加する際は、必ず事前に対話プロンプトまたは `/artifact` でユーザーの承認を得ること
- **秘密情報の保護**: APIキー、データベース接続URL、環境変数（.env の値）をコード内にハードコードしないこと
- **破壊的コマンドの禁止**: `rm -rf` や `--force` を伴う Git コマンドは一切実行しないこと
- **差分の最小化**: リファクタリング時は無関係な既存ロジックを書き換えず、タスクに関連する部分のみを修正すること


## コミット & PRルール

- コミットメッセージ: Conventional Commits（例: `feat: add auth flow`, `fix: header layout`）に準拠すること
- コード修正後は、関連するテストケースとREADME.mdを追加・更新すること