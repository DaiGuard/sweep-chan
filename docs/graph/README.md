# RoboSweep 2027 (`sweep-chan`) グラフ俯瞰（自動生成）

> 本ファイルは `python3 .agents/skills/graph-ops/scripts/graph_cli.py render` により
> `docs/graph/{dependencies,tasks,workflows}.yaml` から自動生成されます。直接編集せず YAML を更新してください。

---

## 1. 契約・アセット依存関係グラフ (`dependencies.yaml`)

```mermaid
flowchart LR
    spec_protocol["spec_protocol\n(docs/specs/protocol.md)"]
    spec_arch["spec_arch\n(docs/specs/software-architecture.md)"]
    spec_pinout["spec_pinout\n(docs/specs/hardware-pinout.md)"]
    contract_protocol["contract_protocol\n(common/protocol/)"]
    cad_sweep_agent["cad_sweep_agent\n(robots/sweep-agent/cad/)"]
    ecad_sweep_agent["ecad_sweep_agent\n(robots/sweep-agent/ecad/)"]
    fw_sweep_agent["fw_sweep_agent\n(robots/sweep-agent/firmware/)"]
    cad_sweep_eye["cad_sweep_eye\n(robots/sweep-eye/cad/)"]
    ecad_sweep_eye["ecad_sweep_eye\n(robots/sweep-eye/ecad/)"]
    fw_sweep_eye["fw_sweep_eye\n(robots/sweep-eye/firmware/)"]
    sim_field_cad["sim_field_cad\n(simulation/assets/field/)"]
    sim_assets["sim_assets\n(simulation/assets/)"]
    sim_models["sim_models\n(simulation/models/)"]
    sim_bridge["sim_bridge\n(simulation/bridge/)"]
    sim_scenarios["sim_scenarios\n(simulation/scenarios/)"]
    spec_protocol -->|"specifies"| contract_protocol
    spec_protocol -->|"aruco_and_ball_constraints"| cad_sweep_agent
    spec_protocol -->|"field_fov_constraints"| cad_sweep_eye
    spec_protocol -->|"field_and_ball_dimensions"| sim_field_cad
    spec_arch -->|"specifies"| fw_sweep_agent
    spec_pinout -->|"constrains_envelope"| cad_sweep_agent
    spec_pinout -->|"constrains_pins"| ecad_sweep_agent
    spec_pinout -->|"constrains_pins"| fw_sweep_agent
    contract_protocol -->|"defines_contract"| fw_sweep_agent
    contract_protocol -->|"defines_contract"| fw_sweep_eye
    contract_protocol -->|"defines_contract"| sim_bridge
    cad_sweep_agent -->|"symlinks_to"| sim_assets
    cad_sweep_eye -->|"symlinks_to"| sim_assets
    sim_field_cad -->|"includes_mesh"| sim_models
    sim_assets -->|"includes_mesh"| sim_models
    cad_sweep_agent -->|"mechanical_envelope"| ecad_sweep_agent
    cad_sweep_eye -->|"mechanical_envelope"| ecad_sweep_eye
    sim_models -->|"simulates_physics"| sim_bridge
    sim_bridge -->|"executes_in"| sim_scenarios
    fw_sweep_agent -->|"evaluated_by"| sim_scenarios
    fw_sweep_eye -->|"evaluated_by"| sim_scenarios
```

---

## 2. マイルストーン別タスク DAG (`tasks.yaml`)

```mermaid
flowchart TD
    T001["✅ T001: エージェントハーネス（Rules / Hooks / Skills）整備"]
    T002["✅ T002: 依存グラフ・タスクDAG・ワークフローグラフ整備"]
    T003["✅ T003: common/protocol/ 通信契約実装（79B VisionFieldPacket + CRC16 + UART定義）"]
    T004["⬜ T004: Python 開発環境（pyproject.toml / uv + pytest + ruff）初期化"]
    T101["⬜ T101: sweep-agent FW 骨格構築（PlatformIO + robot_hal / robot_core / robot_factory + ホストテスト）"]
    T102["⬜ T102: sweep-eye ビジョン認識骨格（ArUco Board 姿勢推定 + ボール検出 + 79B パケット配信）"]
    T103["⬜ T103: ロボアーム UART モックおよび把持・射出シーケンス結合テスト"]
    T201["⬜ T201: MuJoCo モデル構築（field_scene.xml / sweep-agent.xml / sweep-eye.xml）"]
    T202["⬜ T202: MuJoCo ブリッジ実装（sim_camera_server.py / sim_mcu_bridge.py）"]
    T203["⬜ T203: ヘッドレス競技シナリオ & KPI 評価ループ（単一ボール発見→回収→射出）"]
    T301["⬜ T301: sweep-agent ECAD 回路・PCB 設計および KiCad ERC/DRC 検証"]
    T302["⬜ T302: 実機具象ドライバ実装（自機A CoreS3 Lite / 他機B DevKitC-32E）& ベンチテスト"]
    T303["⬜ T303: 実カメラ sweep-eye ⇔ 実機 sweep-agent 統合競技リハーサル"]
    T304["⬜ T304: sweep-agent MCAD 機構・筐体設計（SolidCraft: 車体・アーム/センサ搭載・ArUco天面・STEP/STL出力）"]
    T305["⬜ T305: sweep-eye MCAD カメラマウント・筐体設計（SolidCraft: 天井固定・画角確保・STEP/STL出力）"]
    T306["⬜ T306: 競技フィールド・φ70mm ボール CAD 整備（SolidCraft: field.sc 検証・STEP/STL出力）"]
    T001 --> T002
    T002 --> T003
    T002 --> T004
    T003 --> T101
    T003 --> T102
    T004 --> T102
    T003 --> T103
    T101 --> T103
    T004 --> T201
    T003 --> T202
    T201 --> T202
    T101 --> T203
    T102 --> T203
    T202 --> T203
    T001 --> T301
    T101 --> T302
    T301 --> T302
    T304 --> T302
    T102 --> T303
    T103 --> T303
    T203 --> T303
    T302 --> T303
    T305 --> T303
    T001 --> T304
    T001 --> T305
    T001 --> T306
```

**進捗**: 3 / 16 完了 | **今すぐ着手可能 (Ready)**: T004, T101, T301, T304, T305, T306

| ID | MS | 状態 | 担当 | 依存 | タイトル | 検証Scope |
| :--- | :---: | :---: | :--- | :--- | :--- | :---: |
| `T001` | `M0` | ✅ `done` | `@Dai_Guard` | — | エージェントハーネス（Rules / Hooks / Skills）整備 | `cad` |
| `T002` | `M0` | ✅ `done` | `@Dai_Guard` | T001 | 依存グラフ・タスクDAG・ワークフローグラフ整備 | `graph` |
| `T003` | `M0` | ✅ `done` | `shared` | T002 | common/protocol/ 通信契約実装（79B VisionFieldPacket + CRC16 + UART定義） | `protocol` |
| `T004` | `M0` | ⬜ `todo` **(READY)** | `shared` | T002 | Python 開発環境（pyproject.toml / uv + pytest + ruff）初期化 | `all` |
| `T101` | `M1` | ⬜ `todo` **(READY)** | `@Dai_Guard` | T003 | sweep-agent FW 骨格構築（PlatformIO + robot_hal / robot_core / robot_factory + ホストテスト） | `sweep-agent` |
| `T102` | `M1` | ⬜ `todo` | `@Dai_Guard` | T003, T004 | sweep-eye ビジョン認識骨格（ArUco Board 姿勢推定 + ボール検出 + 79B パケット配信） | `sweep-eye` |
| `T103` | `M1` | ⬜ `todo` | `@Dai_Guard` | T003, T101 | ロボアーム UART モックおよび把持・射出シーケンス結合テスト | `sweep-agent` |
| `T201` | `M2` | ⬜ `todo` | `shared` | T004 | MuJoCo モデル構築（field_scene.xml / sweep-agent.xml / sweep-eye.xml） | `simulation` |
| `T202` | `M2` | ⬜ `todo` | `shared` | T003, T201 | MuJoCo ブリッジ実装（sim_camera_server.py / sim_mcu_bridge.py） | `simulation` |
| `T203` | `M2` | ⬜ `todo` | `shared` | T101, T102, T202 | ヘッドレス競技シナリオ & KPI 評価ループ（単一ボール発見→回収→射出） | `simulation` |
| `T301` | `M3` | ⬜ `todo` **(READY)** | `@Dai_Guard` | T001 | sweep-agent ECAD 回路・PCB 設計および KiCad ERC/DRC 検証 | `ecad` |
| `T302` | `M3` | ⬜ `todo` | `@Dai_Guard` | T101, T301, T304 | 実機具象ドライバ実装（自機A CoreS3 Lite / 他機B DevKitC-32E）& ベンチテスト | `sweep-agent` |
| `T303` | `M3` | ⬜ `todo` | `shared` | T102, T103, T203, T302, T305 | 実カメラ sweep-eye ⇔ 実機 sweep-agent 統合競技リハーサル | `all` |
| `T304` | `M3` | ⬜ `todo` **(READY)** | `@Dai_Guard` | T001 | sweep-agent MCAD 機構・筐体設計（SolidCraft: 車体・アーム/センサ搭載・ArUco天面・STEP/STL出力） | `cad` |
| `T305` | `M3` | ⬜ `todo` **(READY)** | `@blink_led33` | T001 | sweep-eye MCAD カメラマウント・筐体設計（SolidCraft: 天井固定・画角確保・STEP/STL出力） | `cad` |
| `T306` | `M3` | ⬜ `todo` **(READY)** | `shared` | T001 | 競技フィールド・φ70mm ボール CAD 整備（SolidCraft: field.sc 検証・STEP/STL出力） | `cad` |

### マイルストーン定義

- **`M0`**: 開発基盤・エージェントハーネス・通信契約確定
- **`M1`**: 単体実装・ホストテスト・SIL/モック疎通
- **`M2`**: MuJoCo 統合閉ループ（Middle Loop）確立
- **`M3`**: 実機ハードウェア設計・統合・HIL・競技リハーサル

---

## 3. 実行ワークフロー一覧 (`workflows.yaml`)

### `feature_dev_flow` — 標準機能開発フロー（Inner Loop）
- **トリガ**: タスクDAGから単一ドメインのタスクを実行するとき
- **フロー**: `pick_task` (graph-ops) → `implement` (dev-loop) → `verify` (verify-workspace) → `prepare_commit` (dev-loop) → `retro` (harness-retro)

### `contract_update_flow` — 通信契約変更フロー（Contract-First）
- **トリガ**: common/protocol/ または docs/specs/protocol.md を変更するとき
- **フロー**: `impact_analysis` (graph-ops) → `sync_contract` (protocol-change) → `cross_verify` (verify-workspace) → `team_review` (protocol-change)

### `solidcraft_cad_design_flow` — SolidCraft ハードウェア MCAD 設計・検証・同期フロー
- **トリガ**: robots/sweep-agent/cad/, robots/sweep-eye/cad/, または simulation/assets/field/ を SolidCraft で新規設計・修正するとき
- **フロー**: `inspect_and_plan` (solidcraft-cad) → `model_parametric` (solidcraft-cad) → `cad_verify` (solidcraft-cad) → `export_and_sync` (cad-to-sim) → `impact_verify` (verify-workspace) → `retro` (harness-retro)

### `cad_sync_flow` — CAD → シミュレーション反映フロー（エクスポート済み同期用）
- **トリガ**: 手動編集・エクスポート済みの robots/*/cad/ または simulation/assets/field/ をシミュレーションへ同期確認するとき
- **フロー**: `export_cad` (cad-to-sim) → `check_links` (cad-to-sim) → `sim_smoke` (verify-workspace)

### `sim_optimization_loop` — MuJoCo 定量改善ループ（Middle Loop / Step 3 接続用）
- **トリガ**: 走行制御・経路探索・認識アルゴリズムのKPIを反復改善するとき
- **フロー**: `baseline_eval` (verify-workspace) → `propose_change` (dev-loop) → `inner_verify` (verify-workspace) → `kpi_eval` (verify-workspace) → `retro` (harness-retro)
