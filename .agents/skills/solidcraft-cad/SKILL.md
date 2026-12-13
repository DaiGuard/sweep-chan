---
name: solidcraft-cad
description: >-
  Parametric MCAD hardware design, inspection, and export workflow using
  SolidCraft MCP (solidcraft-live / solidcraft / solidcraft_execute) for
  sweep-agent, sweep-eye, and competition field models. Use when designing,
  modifying, or verifying robot/field mechanical CAD (.sc) before syncing to
  MuJoCo via cad-to-sim.
---

# `solidcraft-cad` — SolidCraft ハードウェア MCAD 設計・検証手順

`sweep-agent`・`sweep-eye`・競技フィールド（`field`）の機構・筐体 CAD（`.sc`）を SolidCraft MCP でパラメトリック設計し、数値検証と SSOT エクスポートを行う標準手順。

> **責務分担**:
> - **本スキル (`solidcraft-cad`)**: SolidCraft MCP によるモデリング・編集・寸法/干渉/肉厚の数値検証・外観確認・SSOT `export/` への `.step`/`.stl` 出力。
> - **後段スキル (`cad-to-sim`)**: `simulation/assets/` の相対シンボリックリンク整合検証と MuJoCo MJCF（`simulation/models/*.xml`）への反映。

## 対象 SSOT ファイル

| 対象 | SolidCraft 実体 (`.sc`) | エクスポート出力先 (`export/`) | 参照仕様 |
| :--- | :--- | :--- | :--- |
| **`sweep-agent`** | `robots/sweep-agent/cad/sweep-agent.sc` | `robots/sweep-agent/cad/export/sweep-agent.{step,stl}` | `robots/sweep-agent/AGENTS.md`, `docs/specs/hardware-pinout.md`, `docs/specs/protocol.md` |
| **`sweep-eye`** | `robots/sweep-eye/cad/sweep-eye.sc` | `robots/sweep-eye/cad/export/sweep-eye.{step,stl}` | `robots/sweep-eye/AGENTS.md`, `docs/specs/protocol.md` |
| **`field`** | `simulation/assets/field/field.sc` | `simulation/assets/field/export/field.{step,stl}` | `simulation/AGENTS.md`, `docs/specs/protocol.md` |

## 1. MCP 接続モードの選択と事前リファレンス

1. **ライブ接続とヘッドレス接続の使い分け**:
   - SolidCraft デスクトップが起動中（対象 `.sc` に `.~*.sc.lock` がある、または `127.0.0.1:27878` で待機中）の場合は、**`solidcraft-live`**（または `cad_cad:solidcraft_execute(connect_mode="live")`）を使用する。起動中アプリの強制終了や同一ファイルの二重起動は禁止。
   - デスクトップ非起動・自動バッチ処理時は **`solidcraft`**（ヘッドレス）または `cad_cad:solidcraft_execute(connect_mode="headless")` を使用する。
2. **SolidCraft 内蔵スキルリファレンスの確認**:
   - 単純プリミティブ以外のモデリングに着手する前に、必ず以下を読み込んでコマンド仕様・座標系（mm / deg / Z-up）・既知の落とし穴を確認する：
     - `skill_reference {"skill": "solidcraft-modeling"}`
     - `skill_reference {"skill": "solidcraft-checking", "file": "reference/check-loop.md"}`

## 2. 対象別の必須設計チェックリスト

着手前に以下の数値目標・制約を明確化してからモデリングする。

### `sweep-agent`（自律走行・回収/射出ロボット）
- **迷路エンベロープ**: 16×8 マス迷路通路に対して壁クリアランスを確保した外形寸法（`measure {}` の bbox で確認）。
- **ボール回収・射出機構**: φ70mm 黄色ボールの把持・回収・投擲/射出に必要な開口幅・可動域・ストッパ干渉なし（アーム型 `FEETECH STS3032` ×2 または射出機構）。
- **搭載電装品スペース・取付穴**:
  - メイン MCU（自機A: M5Stack CoreS3 Lite / 他機B: ESP32-DevKitC-32E）
  - 足回り駆動（Roller485 Lite ×2 または DC モータ `NFP-D1618` + `AS5047P` エンコーダ）
  - 4方向距離センサ（`ST-1KL3A` + `SFH4550` ×4：右前・左前・右・左）の視界・光軸確保
  - ボール検出カメラ（`Seeed XIAO ESP32 S3 Sense` 等）の視界確保
  - バッテリ（Li-Po 3S 等）の固定・着脱スペース
- **ArUco Board 天面領域**: 車体天面に 20〜30mm 角複数マーカー（ArUco Board）を天井カメラから視認できる平坦配置領域を確保（アームや配線で常時遮蔽されないこと）。
- **ECAD 整合 (`mechanical_envelope`)**: `robots/sweep-agent/ecad/` の基板外形・マウント穴ピッチ・コネクタ干渉がないこと。

### `sweep-eye`（俯瞰カメラ・ビジョンシステム）
- **画角・配置**: 天井カメラから 16×8 マス迷路全体（四隅含む）を歪み少なく収められる取付高さ・光軸・画角（FOV）の確保。
- **固定剛性・取付部**: カメラ本体、照明、電源/センサ基板（`robots/sweep-eye/ecad/` がある場合）の固定穴・配線経路・振動対策。

### `field`（競技フィールド・ボール）
- **競技寸法**: 16×8 マス迷路の格子寸法・壁厚・壁高および φ70mm 黄色ボール形状の整合。

## 3. Build → Check → Fix → Export ループ

1. **現状確認とチェックポイント**:
   - `inspect_design {"measure": false, "sketches": false}` で既存 `.sc` のタイムライン・ボディ・パラメータ一覧を確認する。
   - 破壊的変更の前に `edit.checkpoint` を作成し、失敗時は `edit.restore_checkpoint` で正確に復元する。
2. **パラメトリック構築・修正**:
   - マジックナンバーを直書きせず、主要寸法はパラメータ式（例: `"L/2 - 10"`）で拘束する。
   - 全スケッチは `sketch.solve` で `dof == 0` となるまで完全拘束する。
   - 既存フィーチャの寸法修正は再構築ではなく `timeline.edit` または `parameters.change` を使う。
   - 複数ステップは `batch`（`report: true`, `verbose: false`）でまとめて適用し、各ステップの差分（`delta`）で意図通りにボディが変化したか確認する（`ok: true` のみで成功とみなさない）。
3. **数値検証（必須ゲート）**:
   - 外形寸法: `measure {}`（bbox）
   - 干渉チェック: `inspect.interference`（意図しない重なりゼロ）
   - 最小肉厚: `inspect.thickness`（3D プリント/加工の最小肉厚確保）
   - 穴径・ボス位置: `body_topology` または `inspect.holes`（締結クリアランス確認）
   - パラメトリック耐性: `batch`（`coalesce_parameters: true`）で主要パラメータを微小変更→`measure`→元に戻してエラーなく再構築できることを確認。
4. **視覚・差分レビュー**:
   - `screenshot {}` で形状・断面を確認する。
   - 既存 `.step` との差分を確認する場合は、`gemcad_viewer_open(path_or_demo="<new>.step", compare_with="<baseline>.step")` で 3-way B-Rep 差分を確認する。
5. **保存および SSOT エクスポート**:
   - `.sc` 本体を SSOT パス（`robots/<robot>/cad/<robot>.sc` または `simulation/assets/field/field.sc`）に保存する。
   - `.step` および `.stl` を対応する `export/` ディレクトリ（例: `robots/sweep-agent/cad/export/sweep-agent.{step,stl}`）へ書き出す。
   - **禁止**: `simulation/assets/{sweep-agent,sweep-eye}/` へ直接エクスポートしないこと（シンボリックリンク破壊防止）。

## 4. 後段同期とコミット前チェック

1. `cad-to-sim` スキルのリンク・鮮度チェックを実行する：
   ```bash
   python3 .agents/skills/cad-to-sim/scripts/check_cad_links.py
   ```
2. 影響範囲に応じた検証（`make loop` / `verify.py --changed`）を実行する。
3. `git status` でロックファイル（`.~*.sc.lock`）が混入していないことを確認する（`.gitignore` で除外済み）。
