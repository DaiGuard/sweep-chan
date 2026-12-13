---
name: verify-workspace
description: >-
  Runs unified verification checks and toolchain diagnostics across the
  sweep-chan workspace (PlatformIO firmware, uv Python tests/lint, protocol
  sync, CAD symlink SSOT, and KiCad ERC/DRC). Use after code or design changes
  to validate workspace health or diagnose installed tools.
---

# `verify-workspace` — ワークスペース横断検証・環境診断

`sweep-chan` リポジトリ全体のビルド・テスト・静的解析・構造整合性を一括またはスコープ別に検証する。

## Commands

1. **ツールチェーン診断（Doctor）**
   ```bash
   python3 .agents/skills/verify-workspace/scripts/verify.py --doctor
   ```
   `pio`, `uv`, `python3`, `cmake`, `ninja`, `kicad-cli`, `solidcraft`, `solidcraft-cli`, `idf.py`, `qemu-system-xtensa` の検出状況を確認する。

2. **全体検証**
   ```bash
   python3 .agents/skills/verify-workspace/scripts/verify.py --scope all
   ```

3. **スコープ別検証**
   変更箇所に応じて高速に絞って実行できる：
   - `--scope graph`: `docs/graph/{dependencies,tasks,workflows}.yaml` の循環依存・参照整合チェック
   - `--scope cad`: `robots/*/cad/` および `simulation/assets/` の SolidCraft SSOT（`.sc` / `export/*.{step,stl}`）存在・鮮度と相対シンボリックリンク整合チェック
   - `--scope protocol`: `common/protocol/` の C/Python 同期チェックおよびテスト実行
   - `--scope sweep-agent`: `robots/sweep-agent/firmware/` の PlatformIO ビルド/テスト（`platformio.ini` が存在する場合）
   - `--scope sweep-eye`: `robots/sweep-eye/firmware/` の `uv run pytest`（テストが存在する場合）
   - `--scope simulation`: `simulation/` の `uv run pytest`（テストが存在する場合）
   - `--scope ecad`: `robots/*/ecad/` の KiCad 回路図/PCB に対する `kicad-cli` チェック（プロジェクトが存在する場合）

## Result Interpretation

- **`PASS`**: チェック成功。
- **`SKIP`**: 対象プロジェクトファイル（`platformio.ini`, `pyproject.toml`, `.kicad_sch` 等）が未配置のためスキップ。異常ではないが、新規プロジェクト追加後は `PASS` になることを確認すること。
- **`FAIL`**: 検証失敗（非ゼロ終了）。ログを確認し修正後に再実行する。
