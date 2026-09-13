# Course Simulation Models

RoboSweep テストコースのマスター 3D モデルおよび地図データ格納ディレクトリです。

---

## 格納ファイル

- **[course.blend](file:///home/dai_guard/Workspaces/sweep-chan/sweep_sim/models/course/course.blend)**:
  - Blender 5.2.1 LTS によるコース全体のマスターデータ。
  - 16 列 × 8 行（全 128 マス）、180 mm × 180 mm セル、外周 48 枚の壁・48 本の支柱、四隅スタートプレートを含む。
- **[course.usd](file:///home/dai_guard/Workspaces/sweep-chan/sweep_sim/models/course/course.usd)**:
  - NVIDIA Isaac Sim 4.x / Omniverse 連携用 USD ファイル。
  - `upAxis = "Z"`, `metersPerUnit = 1.0`（Z-Up、メートル単位系）。
- **[course_map.json](file:///home/dai_guard/Workspaces/sweep-chan/sweep_sim/models/course/course_map.json)**:
  - 全 128 マスの東西南北壁情報およびビットマスク（`NORTH=1, EAST=2, SOUTH=4, WEST=8`）を記録した JSON ファイル。
  - エージェント（sweep_agent）の迷路探索アルゴリズム検証およびビジョン俯瞰システム（sweep_eye）のグラウンドトゥルース照合に使用。

---

## 関連スクリプト

- コースマップ再生成:
  ```bash
  python3 sweep_sim/src/sweep_sim/export_course_map.py
  ```
- Isaac Sim での表示・検証:
  ```bash
  cd sweep_sim
  uv run view_course_isaac --camera sweepeye
  ```
