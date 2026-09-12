## プロジェクト概要

[RoboSweep](https://ntf.or.jp/robosweep/)競技に参加するロボット（sweep-chan）を作成するプロジェクト


このロボットはボディー部、走行部、アーム部、バッテリ部に分かれている。

ボディー部には **`M5Stack CoreS3 Lite`** を搭載しており、内蔵カメラとIMUと、走行部に搭載した **`Roller485 Lite`**のエンコーダを使用して自己位置推定を行う。
さらに、ボディー部の内蔵カメラで黄色ボールの検出を行い、アーム部でボールを把持する。
迷路走行中に壁があるかどうかは、ボディー部下部に搭載した赤外線LEDと赤外線フォトレジスタで行う。

動作シーケンスは以下になります。

1. ボール探索

    地図を知らない状態で、迷路帖を走り回り、マッピングを行いながらボール探索を行う

2. ボールクランプ

    カメラで検出したボール位置をフィードバックしながら位置を合わせ、アーム部でボールをクランプします。

3. ボール運搬

    アーム部でボールを把持したままロボットで走行し、敵陣手前まで運搬する。

4. ボールアンクランプ

    敵陣手前に移動後、敵陣の方向を向いてボールをアンクランプする。それにより、ボールを敵陣に投げ込みます。

ロボットはESP32-S3を搭載しており、開発中はLinux Targetとしてビルドしたプログラムをロボットシミュレータ(NVIDIA Isaac Sim)と連携させてデバック作業を行う

## 技術スタック

- ロボット制御： ESP-IDF
- シミュレーション環境： NVIDIA Isaac Sim
- モデリングツール： Blender + Blender MCP Server
- 機械設計： Fusion360 + Fusion MCP Server
- 電子回路設計： KiCAD + KiCAD MCP Server
- 電子部品検索： JLCPCB Parts + JLCPCB Parts MCP
- 電子部品情報収集： DigiKey + DigiKey MCP
- テストツール関係： Python

## MCPサーバの利用方針

- **Blender MCP**: シミュレーションで使用するコースや環境、ロボットのモデルをUSDで作成する。
- **Fusion360 MCP**: ロボットの構造を確認したい、かんたんな編集を行う
- **KiCAD MCP**: 電子回路の確認、変更を行う
- **JLCPCB Parts MCP**: 電子回路設計を行う際に使用する部品を検索する
- **DigiKey MCP**: 電子パーツのスペックを調べる

## コーディング規約 & スタイル

- C++スタイルガイド： Google C++ Style Guide
- Pythonスタイルガイド： Google Python Style Guide
- フォルダ構成
    ```tree
    sweep-chan
    ├── GEMINI.md
    ├── sweep_hardware/    
    │   ├── electronic/     // 電子回路図面（KiCAD）
    │   └── mechanical/     // 機械図面(Fusion360)
    ├── sweep_sim/
    │   ├── pyproject.toml  // sweep_sim内で使用するパッケージ依存
    │   ├── .python-version // sweep_sim内で使用するPythonバージョン
    │   └── models/
    │       ├── course.blend    // ロボット走行用テストコース
    │       └── course.usd      // course.blendから変換したIsaacSim用USDファイル
    └── sweep_robot/    // ロボット制御ソフトウェア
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