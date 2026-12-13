---
name: protocol-change
description: >-
  Contract-first workflow for modifying communication definitions under
  common/protocol/ (VisionFieldPacket 79B + CRC16 and arm UART ASCII commands).
  Use whenever adding, changing, or deprecating packets, fields, constants,
  or UART commands.
---

# `protocol-change` — 通信契約（`common/protocol/`）変更手順

`common/protocol/` は `sweep-eye`・`sweep-agent`・`simulation/bridge` の契約単一ソース（SSOT）である。変更時は必ず本手順に従う。

## Steps

1. **仕様・ルールの確認**
   - [docs/specs/protocol.md](../../../docs/specs/protocol.md) と [common/protocol/AGENTS.md](../../../common/protocol/AGENTS.md) を確認する。
   - 変更内容が既存仕様（`VisionFieldPacket` 79 Bytes 固定長、ArUco Yaw 1byte 量子化、UART 115200 bps `$...\\n` 形式）と互換か、破壊的変更かを明示する。

2. **影響範囲（Blast Radius）の洗い出し**
   - `docs/graph/` に依存グラフがある場合は参照する。
   - 以下の全依存先で参照箇所を検索し、影響一覧を作成する：
     - `robots/sweep-agent/firmware/`（パケット受信・デコード、アーム UART 送受信）
     - `robots/sweep-eye/firmware/`（パケット生成・エンコード）
     - `simulation/bridge/`（`sim_camera_server.py`, `sim_mcu_bridge.py`）

3. **C/C++・Python・仕様書の同時更新**
   - C/C++ ヘッダと Python 定義を**同一作業単位（同一コミット）**で更新する。
   - C/C++ 側ではパディングによるサイズずれを防ぎ、`static_assert(sizeof(VisionFieldPacket) == 79, ...)`（仕様変更時は新サイズ）でコンパイル時検証する。
   - エンディアン・CRC16 パラメータ（多項式・初期値・対象バイト範囲）を C/C++ と Python で完全一致させる。
   - 仕様変更があれば [docs/specs/protocol.md](../../../docs/specs/protocol.md) も同時に更新する。

4. **相互整合テストの実行**
   - C/C++ と Python 間で同一のテストベクタを使い、エンコード → デコード往復一致、CRC16 正常/破損検知、境界値（`ball_count = 0..6`, `robot_grid = 0..127`）を検証する。
   - 実行コマンド：
     ```bash
     python3 .agents/skills/verify-workspace/scripts/verify.py --scope protocol
     ```

5. **他パートレビュー用サマリの準備**
   - PR / コミット説明に以下を必ず明記し、担当メンバー（`@Dai_Guard` / `@blink_led33` / `@gde_tualet`）のレビューを依頼できる状態にする：
     - 変更概要とバイトレイアウト差分
     - 後方互換性の有無
     - 影響を受けるコンポーネント一覧と更新状況
