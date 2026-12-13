# `simulation/` 開発ルール（MuJoCo 統合テスト環境）

> **仕様書**:
> - 通信プロトコル: `docs/specs/protocol.md`
> - ソフトウェアアーキテクチャ: `docs/specs/software-architecture.md`

本ディレクトリは `sweep-agent`・`sweep-eye`・競技フィールド（16×8マス迷路・黄色ボール φ70mm）を統合検証する MuJoCo シミュレーション環境を管理する。

## 必須ルール（不変条件）

1. **CAD アセットの単一ソース管理（SSOT・シンボリックリンク厳守）**
   - `simulation/assets/sweep-agent/` および `simulation/assets/sweep-eye/` には CAD ファイルを**複製・直接上書きしないこと**。
   - 必ず `robots/<robot>/cad/` 配下の実体への**相対シンボリックリンク**を維持すること。
   - 競技フィールド・ボール・壁の実体のみ `simulation/assets/field/` に配置する。
2. **ディレクトリ責務の分離**
   - `models/`: MJCF 定義（`sweep-agent.xml`, `sweep-eye.xml`, 統合ワールド `field_scene.xml`）。実寸・質量・慣性・摩擦・カメラ画角を明示し、マジックナンバーには単位・根拠コメントを残す。
   - `bridge/`: `sim_camera_server.py`（俯瞰カメラレンダリング配信）、`sim_mcu_bridge.py`（物理状態 ⇔ `sweep-agent` SIL/HIL 中継）。通信フォーマットは必ず `common/protocol/` を参照する。
   - `scenarios/`: ボール配置パターン・外乱テスト等の再現可能なテストシナリオ。
3. **ヘッドレス実行と定量評価**
   - エージェントが自律ループ（Middle Loop）で検証できるよう、シナリオはヘッドレス実行可能とし、終了コード（Pass/Fail）および定量メトリクス（回収/射出成功率、所要時間、壁衝突回数等）を機械可読な形式で出力する設計を優先する。
4. **Python 環境管理**
   - 実行・テストには **`uv`** を使用する。依存パッケージの追加（`uv add`, `pip install` 等）はユーザー承認必須。
