# `robots/sweep-eye/` 開発ルール（俯瞰カメラ・ビジョンシステム）

> **仕様書**:
> - 通信プロトコル: `docs/specs/protocol.md`

本ディレクトリは天井カメラによるフィールド全体撮影・迷路壁認識・ボール位置検出・ロボット自己位置姿勢（ArUco Board）推定および配信を行うビジョンシステム（CAD / ECAD / Firmware）を管理する。

## Firmware / Vision Software (`firmware/`) の不変条件

1. **Python 環境管理**
   - Python 実行・テスト・リンタには **`uv`**（`uv run pytest`, `uv run ruff` 等）を使用する。
   - パッケージ追加（`uv add`, `pip install` 等）は環境変更に該当するため、必ずユーザー承認を得ること。
2. **通信契約の厳守**
   - ロボット本体への配信パケットは `common/protocol/` の `VisionFieldPacket`（79 Bytes + CRC16、10〜20Hz）を使用する。独自にバイナリ構造をハードコードしないこと。
   - ArUco Board 方式で一部マーカー遮蔽時にも中心座標・Yaw 角（1byte 量子化）を安定算出できるようテストを整備する。
3. **実カメラと MuJoCo シミュレーションの共通パイプライン**
   - 実機カメラ不在時でも `simulation/bridge/sim_camera_server.py` からの仮想カメラ映像や録画データで認識パイプラインを単体・結合テストできるよう、画像入力ソースを抽象化すること。

## CAD (`cad/`) / ECAD (`ecad/`) の不変条件

- `robots/sweep-eye/cad/` がカメラマウント・筐体の SolidCraft 実体（`.sc`）および `export/`（`.step`, `.stl`）の **単一ソース（SSOT）**。
- SolidCraft MCP による設計・編集・数値検証（画角/干渉/固定剛性）・エクスポートは `.agents/skills/solidcraft-cad/SKILL.md` に従う（デスクトップ起動中は `solidcraft-live` を使用し、`.~*.sc.lock` はコミットしない）。
- `simulation/assets/sweep-eye/` から相対シンボリックリンクで参照されるため、ファイル名・配置変更時はシミュレーション側との整合を確認する。
- ECAD を追加・更新した場合は `kicad-cli` で ERC / DRC を検証する。
