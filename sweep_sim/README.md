# sweep_sim

RoboSweep 競技用ロボット（sweep-chan）のシミュレーション環境（NVIDIA Isaac Sim / Blender）およびコースモデル管理パッケージです。

---

## コース仕様と制約条件（Course Specifications & Constraints）

本シミュレーション環境で使用するテストコース（[course.blend](file:///home/dai_guard/Workspaces/sweep-chan/sweep_sim/models/course/course.blend) / [course.usd](file:///home/dai_guard/Workspaces/sweep-chan/sweep_sim/models/course/course.usd) / [course_map.json](file:///home/dai_guard/Workspaces/sweep-chan/sweep_sim/models/course/course_map.json)）は、以下の規格および制約に基づいて形成されています。

### 1. 基本寸法規格

- **グリッド構成**: 16 列 × 8 行（全 128 マス）
- **セル（1区画）寸法**: 180 mm × 180 mm（マイクロマウス規格準拠）
- **コース走行エリア寸法**: 幅 2,880 mm × 奥行 1,440 mm
- **ベース床寸法**: 幅 2,940 mm × 奥行 1,500 mm × 厚み 18 mm（各辺 30 mm の外枠マージン）
- **壁（Wall）寸法**:
  - 長さ: 172 mm（支柱間隔 180 mm、支柱厚 12 mm に適合）
  - 高さ: 50 mm
  - 厚み: 12 mm
  - 外観: 白パネル（Powder Coat White）＋ 赤色上端トップ（Powder Coat Red）
- **支柱（Poll）寸法**:
  - 断面: 12 mm × 12 mm
  - 高さ: 50 mm
  - 外観: 白柱（Powder Coat White）＋ 赤色キャップ（Powder Coat Red）

### 2. 座標系（Coordinate System）

- **原点 `(0, 0)`**: コース南西角（South-West）のセルを `(x=0, y=0)` とする。
- **X 軸（East）**: 東方向（列 `x = 0 .. 15`）
- **Y 軸（North）**: 北方向（行 `y = 0 .. 7`）
- **Z 軸（Up）**: 上方向（Isaac Sim / Blender 共通で `upAxis = "Z"`）

```text
+Y (North: y=7)
 ^
 |  [NW: (0,7)] ---------------- [NE: (15,7)]
 |      |                              |
 |      |          16 x 8 マス          |
 |      |                              |
 |  [SW: (0,0)] ---------------- [SE: (15,0)]
 +--------------------------------------------> +X (East: x=15)
(0,0)
```

### 3. コース生成・配置の制約条件

1. **外周壁の完全閉塞（Perimeter Enclosure）**
   - シミュレーション実行中にロボットがコース外へ落下・脱走しないよう、外周全 48 箇所（長辺南北 32 枚、短辺東西 16 枚）の壁はすべて設置（表示）する。
   - 外周格子点にある全 48 本の支柱もすべて設置（表示）する。

2. **四隅のロボットスタート位置（Start Positions）**
   - コースの四隅の 4 セルをロボットのスタート位置とする。
     - 南西（SW）: `(0, 0)`
     - 南東（SE）: `(15, 0)`
     - 北西（NW）: `(0, 7)`
     - 北東（NE）: `(15, 7)`
   - 各スタートセルには 180 mm × 180 mm のスタートプレート（床面）が敷かれている。
   - 各スタートセルは、3 面が壁で囲まれ、縦方向（北または南）の 1 方向のみが開口した袋小路（次数 1）の構造とする。

3. **全マス移動可能性（Full Reachability / Connectivity）**
   - 迷路内の全 128 マスは孤立した閉域がなく、任意のスタート位置からすべてのマスへ相互に走行・到達可能な単一の連結グラフ（Connected Graph）であること。

4. **迷路性・回遊性（Maze Topology）**
   - 単調な一本道（全域木）ではなく、適度な分岐、行き止まり（Dead ends: 20 箇所）、およびループ（Cycles: 20 箇所）を有し、ボール探索走行・マッピング走行アルゴリズムの検証に適したトポロジーを形成する。

5. **支柱（Poll）の配置整合性（No Floating Polls）**
   - 壁が存在する端点・交差点の支柱はすべて設置（表示）する。
   - 壁が 1 本も接続していない格子点（壁接続数 = 0）には支柱を設置（表示）しない。これにより、通路中央に孤立した支柱が残るのを防ぎ、走行障害を排除する。

---

## 迷路レイアウト図（ASCII Art）

- `+`: 支柱（Poll）
- `---` / `|`: 壁（Wall）
- 空白: 通路

```text
+---+---+---+---+---+---+---+---+---+---+---+---+---+---+---+---+
|   |           |       |                           |       |   |  y=7 (北)
+   +   +   +---+   +   +   +---+       +---+---+   +   +---+   +
|       |   |       |           |           |   |               |  y=6
+   +   +   +   +---+       +   +   +---+---+   +---+---+---+---+
|   |       |               |       |       |       |           |  y=5
+   +   +   +---+---+   +   +   +---+   +   +---+   +---+       +
|       |           |   |               |       |   |   |       |  y=4
+---+   +   +---+---+---+   +   +---+---+       +   +   +   +   +
|       |   |       |   |   |   |   |           |       |   |   |  y=3
+   +   +   +   +---+   +   +   +   +           +   +---+   +   +
|   |   |           |           |   |           |           |   |  y=2
+---+---+   +---+   +   +       +   +       +   +           +   +
|       |       |       |       |           |               |   |  y=1
+   +   +   +---+---+   +       +   +---+   +       +---+---+   +
|   |       |           |                   |               |   |  y=0 (南)
+---+---+---+---+---+---+---+---+---+---+---+---+---+---+---+---+
 x=0 1   2   3   4   5   6   7   8   9  10  11  12  13  14  15
```

---

## 関連ファイルとツール

- **[course/course.blend](file:///home/dai_guard/Workspaces/sweep-chan/sweep_sim/models/course/course.blend)**: コース全体のマスター Blender モデル。
- **[course/course.usd](file:///home/dai_guard/Workspaces/sweep-chan/sweep_sim/models/course/course.usd)**: Isaac Sim 連携用 USD ファイル（`upAxis = "Z"`, `metersPerUnit = 1.0`）。
- **[course/course_map.json](file:///home/dai_guard/Workspaces/sweep-chan/sweep_sim/models/course/course_map.json)**: 全 128 マスの東西南北壁情報およびビットマスク（`NORTH=1, EAST=2, SOUTH=4, WEST=8`）を記録した JSON ファイル。
- **[sweep_agent/](file:///home/dai_guard/Workspaces/sweep-chan/sweep_sim/models/sweep_agent)**: エージェント（sweep-chan）のシミュレーションモデル（Blend / USD）。
- **[sweep_eye/](file:///home/dai_guard/Workspaces/sweep-chan/sweep_sim/models/sweep_eye)**: ビジョン俯瞰システム（Arducam 8MP IMX219 175° 超広角カメラ）のシミュレーションモデル。
  - `sweep_eye_camera.usda`: 焦点距離 1.3mm、アパーチャ 3.68×2.76mm、SW(0,0) セル直上 (0.09, 0.09, 0.95)m コース中心指向カメラ USD 定義。
  - `sweep_eye.usd`: Isaac Sim 連携用バイナリ USD モデル。
- **[export_course_map.py](file:///home/dai_guard/Workspaces/sweep-chan/sweep_sim/src/sweep_sim/export_course_map.py)**: Blender モデルから `course_map.json` を再生成するスクリプト。
  ```bash
  python3 sweep_sim/src/sweep_sim/export_course_map.py
  ```
- **[view_course_isaac.py](file:///home/dai_guard/Workspaces/sweep-chan/sweep_sim/src/sweep_sim/view_course_isaac.py)**: `course.usd` および Arducam 175° 俯瞰カメラを Isaac Sim GUI で起動・表示するビューアースクリプト。
  ```bash
  # sweep_sim ディレクトリ内で実行
  cd sweep_sim

  # Arducam 175° 鉛直俯瞰カメラ視点で起動（デフォルト）
  uv run view_course_isaac --camera sweepeye

  # コース全体を見下ろす斜め俯瞰パースペクティブ視点で起動
  uv run view_course_isaac --camera persp

  # リポジトリルートから直接実行する場合
  uv run --directory sweep_sim view_course_isaac --camera sweepeye
  ```
- **[view_course_genesis.py](file:///home/dai_guard/Workspaces/sweep-chan/sweep_sim/src/sweep_sim/view_course_genesis.py)**: Genesis (`genesis-world`) による超高速・軽量コースビューアースクリプト（起動数秒）。
  マスターモデル `models/course/course.usd` を直接エンティティ（`gs.morphs.USD`）としてロードし、高速にシーンを構築・描画します（USD が存在しない場合は `course_map.json` からのプロシージャル生成に自動フォールバック）。素早いコース確認やカメラ視点テストに最適です。
  ```bash
  # sweep_sim ディレクトリ内で実行
  cd sweep_sim

  # Arducam 175° 俯瞰カメラ視点で即時インタラクティブ起動（デフォルト）
  uv run view_course_genesis --camera sweepeye

  # コース全体を見下ろす斜め俯瞰パースペクティブ視点で起動
  uv run view_course_genesis --camera persp

  # ヘッドレスモードでスクリーンショット保存のみ実行
  uv run view_course_genesis --headless --camera sweepeye

  # リポジトリルートから直接実行する場合
  uv run --directory sweep_sim view_course_genesis --camera sweepeye
  ```



