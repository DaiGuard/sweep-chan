---
name: cad-to-sim
description: >-
  Workflow for exporting SolidCraft CAD models from robots/*/cad/ and syncing
  them into simulation/assets/ via relative symlinks while maintaining SSOT
  and MuJoCo MJCF consistency. Use when editing robot/field CAD or updating
  simulation meshes.
---

# `cad-to-sim` — CAD → MuJoCo シミュレーション連携手順

CAD モデルと MuJoCo シミュレーションの単一ソース管理（SSOT）を維持しながらメッシュ・形状を更新する手順。

> **上流スキルとの役割分担**: SolidCraft MCP を用いた `.sc` の新規設計・パラメトリック編集・数値検証（寸法/干渉/肉厚）・エクスポート手順は [`solidcraft-cad`](../solidcraft-cad/SKILL.md) を参照すること。本スキルはエクスポート後のリンク整合と MuJoCo MJCF 反映を担う。

## SSOT ルール

- **ロボット CAD 実体**: `robots/sweep-agent/cad/` および `robots/sweep-eye/cad/`（`<robot>.sc` および `export/<robot>.step`, `export/<robot>.stl`）
- **フィールド CAD 実体**: `simulation/assets/field/`（`field.sc` および `export/field.step`, `export/field.stl`）
- **シミュレーション参照**: `simulation/assets/sweep-agent/` および `simulation/assets/sweep-eye/` は実体を複製せず、`robots/<robot>/cad/` への**相対シンボリックリンク**のみを置く。

## Steps

1. **実体ディレクトリでの編集・エクスポート**
   - `solidcraft-cad` スキルに従い、SolidCraft で `robots/<robot>/cad/<robot>.sc`（または `simulation/assets/field/field.sc`）を更新・数値検証し、`export/` 配下に `.step` / `.stl` を書き出す。
   - `sweep-agent` の天面には ArUco Board（20〜30mm 角複数マーカー）の配置領域が確保されていることを確認する。

2. **シンボリックリンク・エクスポート鮮度の検証**
   付属スクリプト [check_cad_links.py](./scripts/check_cad_links.py) を実行する：
   ```bash
   python3 .agents/skills/cad-to-sim/scripts/check_cad_links.py
   ```
   - 非シンボリックリンクの実体ファイル、絶対パスリンク、壊れたリンク（リンク先不存在）がないことを確認する。
   - `.sc` 本体より `export/*.step` / `export/*.stl` が古くなっている警告（`[WARN]`）が出た場合は、SolidCraft から再エクスポートして鮮度を揃える。
   - 新しいエクスポートファイルを追加した場合は、`simulation/assets/<robot>/` から相対パスでリンクを作成する：
     ```bash
     ln -sfn ../../../robots/sweep-agent/cad/export/<file>.stl simulation/assets/sweep-agent/<file>.stl
     ```

3. **MuJoCo MJCF との整合確認**
   - `simulation/models/sweep-agent.xml`, `sweep-eye.xml`, `field_scene.xml` が存在する場合、メッシュ参照名・スケール（mm → m 変換など）・質量/慣性・車輪摩擦・カメラ位置/画角（`fovy`）にズレがないか確認する。
   - ロックファイル（`.~*.sc.lock`）が Git 追跡対象に入っていないことを確認する（`.gitignore` で除外済み）。
