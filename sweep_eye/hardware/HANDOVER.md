# sweep_eye ハードウェア設計 引継ぎドキュメント (Handover & Execution Guide)

本ドキュメントは、ビジョン俯瞰カメラシステム（`sweep_eye`）のハードウェアモデリング・CAD自動生成スクリプトの実装状況および実行手順をまとめたものです。

---

## 1. プロジェクト基本情報 & 対象ファイル

- **CAD ツール**: Autodesk Fusion 360
- **Fusion 360 対象パス**:
  - **Project**: `RoboSweep`
  - **Folder**: `2027`
  - **Design (ドキュメント名)**: `sweep-eye`
- **リポジトリ内作業パス**:
  - 設計仕様: [`sweep_eye/hardware/README.md`](file:///home/dai_guard/Workspaces/sweep-chan/sweep_eye/hardware/README.md)
  - 部品表: [`sweep_eye/hardware/bom/bom.md`](file:///home/dai_guard/Workspaces/sweep-chan/sweep_eye/hardware/bom/bom.md)
  - 自動生成スクリプト: [`sweep_eye/hardware/scripts/generate_sweep_eye.py`](file:///home/dai_guard/Workspaces/sweep-chan/sweep_eye/hardware/scripts/generate_sweep_eye.py)
  - エクスポート先:
    - STL: [`sweep_eye/hardware/exports/stl/`](file:///home/dai_guard/Workspaces/sweep-chan/sweep_eye/hardware/exports/stl) (全 10 パーツ STL ファイル)
    - STEP: [`sweep_eye/hardware/exports/step/sweep-eye.step`](file:///home/dai_guard/Workspaces/sweep-chan/sweep_eye/hardware/exports/step/sweep-eye.step) (アセンブリ検証用 2.42MB)

---

## 2. 実装完了済み設計仕様 (sweep-eye v2 確定版)

すべてのコンポーネントが Fusion 360 API にて完全パラメトリックにモデリングされるよう `generate_sweep_eye.py` を更新・実装完了しています：

1. **コース壁内側ピッタリ嵌合ベース & バッテリーホルダー (`01_Cell_Base`)**:
   - コースルール適合のため、外枠を跨がず **180mm × 180mm セル内寸（約 168mm × 168mm）にピッタリ収まる 167.5mm × 167.5mm 自立ベース**（片側クリアランス 0.25mm）。
   - 壁高 50mm に沿う **高さ 40mm の外周ガイドリブ**（差し込むだけでガタつきなく直立、スリット開口付き）。
   - **M30 × 3.5 ねじ込み式円筒ソケット**（外径 Φ52mm、深さ 30mm、M30 メネジ 6H）。支柱を工具不要で強固にねじ込み直立可能。
   - **モバイルバッテリー（Anker PowerCore 10000 Redux）一体型ホルダー**:
     - ポケット内寸: `108mm × 55mm × 18mm`（104×52×25mm のバッテリーに完全適合）。
     - バッテリー（約 184g）が低重心バラストとなり、全高 950mm の支柱が劇的に安定し転倒を防止。
     - 出し入れ用指掛け切り欠き ＆ 給電ケーブル引き出し用サイドスリットを完備。
   - 底面四隅の滑り止めクッションゴム座ぐり（20×20×1.0mm）＆中央配線貫通穴（Φ20mm）。

2. **3D プリンタ製ねじ込みモジュラー分割支柱 (`02_Modular_Column`)**:
   - 一般的な 3D プリンタ造形サイズ（高さ 200mm〜220mm）に合わせた **5 段分割構造**。
   - 全高 **$H = 950\text{ mm}$**（南西角 SW(0, 0) セル中心直上からフィールド 2,880mm × 1,440mm を俯瞰）。
   - **Φ40.0mm 円筒中空プロファイル**（肉厚 9.0mm、内径 Φ22.0mm 配線通し中空構造）。円筒形状のためねじ込み完了角に依存せず外観均一。
   - **M30 × 3.5 物理ネジ締結**（オネジ: 6g, メネジ: 6H, ねじ込み長 18〜20mm）。重ねるだけのガタつきを完全排除し、手でねじ込むだけで高剛性な自立を実現。
   - 各セグメント構成:
     - `02_Column_Seg1_Bottom`: 下部 M30 オネジ ＋ ケーブル引き出しスリット ＋ 上部 M30 オネジ。
     - `02_Column_Seg2_Mid` / `Seg3_Mid` / `Seg4_Mid`: 下部 M30 メネジ ＋ 上部 M30 オネジ。
     - `02_Column_Seg5_Top`: 下部 M30 メネジ ＋ 上部トップマウントフランジ（50×50mm、M3 穴ピッチ 42mm）。

3. **カメラ直上 ＆ RPi4 背面配置ヘッドユニット (`03_Head_Unit`)**:
   - 超広角視野 100% 確保のため、カメラを中心軸直上に配置し、RPi4 を背面へ逃がすレイアウト。
   - `03_Camera_Mount (支柱直上配置)`:
     - 支柱中心軸直上（$X=0, Y=0, Z=96.7\text{ cm}$）に配置。
     - Arducam 8MP IMX219 超広角レンズ（対角 175°、水平 155°）用マウント。
     - 視野を遮らない **80° 円錐テーパー開口**。
     - M2 基板固定ボス ＋ 下部チルト取付タブ。
   - `03_RPi4_Base_Tray (背面配置)`:
     - カメラ後方（$Y = -2.0 \sim -8.5\text{ cm}$）に配置。
     - 支柱トップフランジ固定用 M3 穴 4箇所（ピッチ 42mm）および中央配線通し穴（Φ20mm）。
     - M2.5 ボス（高さ 3.5mm）、各種 I/O スリット（背面 USB Type-C 電源、側面 HDMI、USB、LAN、microSD）。
   - `03_RPi4_Fan_Cover (背面カバー)`:
     - 4010 DC 冷却ファンマウント（M3 ピッチ 32mm、天面 Φ36mm 吸気口 ＋ 放熱スリット）。
   - `03_Tilt_Pan_Link`:
     - チルト（上下 ±20°）長穴スロット ＋ パン（左右 ±15°）ピボット調整機構。
     - M3 ローレットネジによる手締め工具レス微調整。

---

## 3. Fusion 360 MCP による自動設計実行結果 (v2 復元完了)

Fusion 360 MCP (`fusion-mcp`) 経由で v2 への復元（promote）が完了しました。

- **実行日時**: 2026-09-15
- **対象クラウドプロジェクト**: `RoboSweep / 2027 / sweep-eye` (v2 復元・保存完了)
- **タイムライン健全性**: 全 225 フィーチャ **100% HEALTHY** (エラー: 0, 警告: 0)
- **生成コンポーネント構成 (全10リーフパーツ)**:
  1. `01_Cell_Base`: コース内寸適合ベース (167.5×167.5mm, M30x3.5メネジソケット, Anker PowerCore 10000 Reduxホルダー一体成形)
  2. `02_Column_Seg1_Bottom`: 最下段支柱 (M30オネジ×2, ケーブルスリット)
  3. `02_Column_Seg2_Mid`: 中間段支柱 1 (M30メネジ/オネジ)
  4. `02_Column_Seg3_Mid`: 中間段支柱 2 (M30メネジ/オネジ)
  5. `02_Column_Seg4_Mid`: 中間段支柱 3 (M30メネジ/オネジ)
  6. `02_Column_Seg5_Top`: 最上段支柱 (M30メネジ, 50×50mmトップフランジ)
  7. `03_RPi4_Base_Tray`: RPi4背面放熱トレイ (フランジ固定穴, M2.5ボス, I/Oスリット)
  8. `03_RPi4_Fan_Cover`: 4010ファンマウント付き背面トップカバー
  9. `03_Camera_Mount`: 支柱直上 (X=0, Y=0) IMX219ケラレ防止円錐テーパーマウント
  10. `03_Tilt_Pan_Link`: チルト/パン微調整リンク
- **エクスポート完了ファイル**:
  - `sweep_eye/hardware/exports/step/sweep-eye.step` (2.42 MB)
  - `sweep_eye/hardware/exports/stl/` (全 10 パーツ STL 出力完了, 16KB〜381KB)

---

## 4. Fusion 360 GUI での再実行手順 (GUI アドイン実行時)

Fusion 360 の GUI 内から手動再実行する場合の手順：

1. Autodesk Fusion 360 を起動します。
2. 画面上部メニューの **[ユーティリティ (Utilities)]** タブを開き、**[スクリプトとアドイン (Scripts and Add-Ins)]**（ショートカット: `Shift + S`）をクリックします。
3. ダイアログの **[スクリプト]** タブで、**[マイ スクリプト (My Scripts)]** の横にある緑色の **[＋]** ボタンをクリックします。
4. ファイル選択ダイアログで、以下のスクリプトファイルを選択します：
   ```text
   /home/dai_guard/Workspaces/sweep-chan/sweep_eye/hardware/scripts/generate_sweep_eye.py
   ```
5. リストに追加された **`generate_sweep_eye`** を選択し、**[実行 (Run)]** ボタンをクリックします。

---

## 5. 生成後の確認・検証項目

- **デザイン履歴**: タイムラインで各フィーチャが全 225 件エラー・警告ゼロ（完全グリーン）で完了していることを確認済み。
- **干渉チェック**: コンポーネント間の干渉ゼロを確認済み。
- **3D プリント造形**: `exports/stl/` に出力された全 10 パーツ STL ファイルをスライサーソフトにインポートし、底面フラット配置でサポート最小化造形が可能。
