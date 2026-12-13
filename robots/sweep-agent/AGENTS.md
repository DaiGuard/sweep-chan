# `robots/sweep-agent/` 開発ルール（走行ロボット本体・FW / ECAD / CAD）

> **仕様書**:
> - ソフトウェアアーキテクチャ: `docs/specs/software-architecture.md`
> - ハードウェア構成・GPIOピン配列: `docs/specs/hardware-pinout.md`
> - 通信プロトコル: `docs/specs/protocol.md`

本ディレクトリは自律走行・ボール回収/射出ロボット本体（自機A: M5Stack CoreS3 Lite 軸 / 他機B: ESP32-DevKitC-32E 軸）の CAD・ECAD・Firmware を管理する。

## Firmware (`firmware/`) の不変条件

1. **HAL 境界の厳守（機種非依存コア）**
   - `main / robot_core` に機種分岐（`#ifdef`）を一切書かないこと。
   - 機種切替の `#ifdef` は `robot_factory.cpp` のみに局所化し、ヒープ断片化防止のため `static` 生成を行う。
   - 上位制御は `robot_hal`（`IDriveBase`, `IShooter`, `IGamepad`, `ISensorSuite`）経由でのみハードウェアにアクセスする。
2. **リアルタイム性・スレッド安全**
   - FreeRTOS タスク構成（TASK 1: 20ms 通信 / TASK 2: 10ms 制御 / TASK 3: 10ms HAL / TASK 4: 100ms テレメトリ）を遵守する。
   - タスク間共有データ（`GamepadState`, 目標速度指令, `ShooterCommand`, `DriveFeedback`, 自己位置）は必ず Mutex / Queue で保護する。
   - 異常・通信途絶・過負荷時は即座にフェイルセーフ（脱力/停止・`ERROR` 遷移）へ入れること。
3. **ビルド・検証ツールチェーン**
   - **PlatformIO（`pio`）をベース**とし、必要に応じて ESP-IDF（`idf.py`）および QEMU シミュレーションを併用する。
   - 3ターゲット（`robot_a`, `robot_b`, `qemu` / ホスト単体テスト）のビルド・テストが壊れていないことを確認する。
   - **実機書き込み（`pio run -t upload`, `idf.py flash` 等）および実機アクチュエータ駆動は必ずユーザー承認を得ること。**
4. **通信契約の参照**
   - ビジョンパケット（79B）およびアーム UART コマンドは `common/protocol/` の定義を参照し、独自定義を作らない。

## ECAD (`ecad/`)・GPIO ピン制約

- ピン割当変更時は必ず `docs/specs/hardware-pinout.md` を確認し、以下の制約を厳守すること：
  - **M5Stack CoreS3 Lite**: 内部 I2C アドレス（`0x34`, `0x38`, `0x51`, `0x69`）との競合回避、使用不可ピン（`GPIO4, 14, 19-20, 22-37, 43-44`）および Strapping ピン（`GPIO0, 3, 45, 46`、特に `0, 45` の外部プルアップ/ダウン禁止）を使用しない。
  - **ESP32-DevKitC-32E**: 使用不可ピン（`GPIO1, 3, 6-11, 37-38`）厳禁、`GPIO34-36, 39` は入力専用、Wi-Fi 使用時の ADC2 アナログ入力不可、Strapping ピン（`GPIO0, 2, 5, 12, 15`）注意。
- KiCad 変更時は `kicad-cli` による ERC / DRC を確認する。

## CAD (`cad/`) の不変条件

- `robots/sweep-agent/cad/` が SolidCraft ネイティブ（`.sc`）および `export/`（`.step`, `.stl`）の **単一ソース（SSOT）**。
- SolidCraft MCP による設計・編集・数値検証（寸法/干渉/肉厚/穴径）・エクスポートは `.agents/skills/solidcraft-cad/SKILL.md` に従う（デスクトップ起動中は `solidcraft-live` を使用し、`.~*.sc.lock` はコミットしない）。
- `simulation/assets/sweep-agent/` から相対シンボリックリンクで参照されるため、エクスポートファイル名を変更する場合はシミュレーション側の参照も必ず同時に確認する。
- 車体天面には ArUco Board（20〜30mm 角複数マーカー）の配置スペースを確保すること。
