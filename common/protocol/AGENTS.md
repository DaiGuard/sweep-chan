# `common/protocol/` 開発ルール（通信契約・単一ソース）

> **仕様書**: `docs/specs/protocol.md`

本ディレクトリは `sweep-eye`（ビジョン俯瞰システム）、`sweep-agent`（走行ロボット本体・アーム部）、`simulation/bridge`（MuJoCo 中継）間の通信契約の **単一ソース（Single Source of Truth）** である。

## 必須ルール（不変条件）

1. **契約駆動開発（Contract-First）**
   - 通信パケット定義・定数・エラーコード・コマンド文字列は必ず本ディレクトリで一元管理し、各ロボットやシミュレータ側へ独自コピーやハードコードをしないこと。
   - 構造体・コマンドを変更する場合は PR と他パートメンバー（`@Dai_Guard` / `@blink_led33` / `@gde_tualet`）のレビューを必須とする。
2. **C/C++ と Python の同時更新・完全整合**
   - C/C++ ヘッダと Python モジュールは常に同一コミットで同期更新する。
   - `VisionFieldPacket` は **固定長 79 Bytes** を厳守し、パディング禁止（packed または明示シリアライズ）、エンディアンおよび CRC16 計算仕様を C / Python 間で完全一致させる。
   - UART ASCII プロトコル（`$` 開始・`\n` 終端, 115200 bps）のコマンド・応答フォーマットも共通定数・テストベクタで検証する。
3. **変更時の影響確認**
   - 本ディレクトリを変更したら、以下の依存先との整合を確認すること：
     - `robots/sweep-agent/firmware/`（パケット受信・デコード、アーム UART 送受信）
     - `robots/sweep-eye/firmware/`（パケット生成・エンコード）
     - `simulation/bridge/`（シミュレーション中継・モック）
4. **自動検証**
   - C 側 `static_assert`（サイズ・オフセット検証）と Python 側 `uv run pytest`（相互エンコード/デコード・CRC16・異常パケット検証）がすべて通る状態でのみ完了とする。
