# 共通ソフトウェアアーキテクチャ仕様（PlatformIO / ESP-IDF + QEMU）

> **参照元**: Google Drive `Public/RoboSweep2027/` — `ロボスイープ競技 共通ソフトウェアアーキテクチャ構想.pptx`

2機体（自機A / 他機B）とも「自動機」をベースにコアロジックを完全共有し、機体差（駆動系・射出回収機構・ピン配置）を HAL と設定で吸収する。

---

## 1. コンポーネント階層構造

1. **`main / robot_core`**（完全共通アプリケーション層・機種非依存）
   - FreeRTOS タスク管理、自動走行、オドメトリ・自己位置推定、手動/自動モード切替（PS5 DualSense BLE による手動介入・緊急停止）、フェイルセーフ。
   - **制約**: 機種分岐（`#ifdef`）を一切持たないこと。
2. **`robot_hal`**（C++ 抽象インターフェース層 / 純粋仮想クラス・POD構造体）
   - `IDriveBase`: `init(DriveParams)`, `setNormalizedVelocity(lin, ang)`, `update(dt_sec)`, `getFeedback() : DriveFeedback`
     - 上位指令は正規化速度 $u_v, u_\omega \in [-1.0, 1.0]$ とし、運動学変換で左右目標角速度 $\omega_L, \omega_R\ [\mathrm{rad/s}]$ を算出して具象ドライバへ渡す。
   - `IShooter`: `init()`, `sendCommand(ShooterCommand)`, `update(dt_sec)`, `getState() : ShooterState`, `emergencyStop()`
     - 共通ステートマシン: `IDLE` → `PREPARING` → `INTAKING` → `READY` → `SHOOTING` → 自動復帰（`PREPARING` または `IDLE`）。全状態から `ERROR` へ遷移可能（タイムアウト・過負荷時は即座に脱力/停止）。
   - `IGamepad`: `update()`, `getState() : GamepadState`（`DualSenseBleGamepad` 等）
   - `ISensorSuite`: `update(dt)`, `getData() : SensorData`（`UnifiedSensorSuite`, `QemuVirtualSensors` 等）
3. **`robot_config`**（機体固有パラメータ層）
   - トレッド幅、タイヤ径、PIDゲイン、GPIOピン番号・ペリフェラルポート定義。
4. **具象ドライバ層**
   - `driver_common_hw` / `driver_my_robot`（自機A）: `UnifiedDrive`（Roller485 I2C）、シリアルサーボ（FEETECH STS3032）、統一センサ群。
   - `driver_mechanism` / `driver_other_robot`（他機B）: `AltDrive`（DCモータ PWM + PCNT + ソフトPID）、ベルト/欠け歯車射出機構、外部センサ群。
   - `driver_qemu_sim`（QEMUシミュレーション）: `QemuVirtualDrive`（一次遅れ応答モデル）、`QemuVirtualShooter`（タイマ遷移）、`QemuVirtualSensors`、仮想PS5入力スタブ。
5. **Factory パターン**
   - `#ifdef` は `robot_factory.cpp` のみに局所化し、ヒープ断片化防止のため `static` 生成を行う。

---

## 2. ビルドターゲット切替（PlatformIO / Kconfig・sdkconfig）

PlatformIO（`pio`）をベースとしつつ、必要に応じて ESP-IDF ネイティブ / QEMU を併用する。CMake / `sdkconfig`（または対応する `platformio.ini` 環境）の組み合わせで実機2機種とシミュレーションを切り替える。

- **自機（自動機 A）**: `SDKCONFIG_DEFAULTS="sdkconfig.defaults;sdkconfig.robot_a"`
- **他機（自動機 B）**: `SDKCONFIG_DEFAULTS="sdkconfig.defaults;sdkconfig.robot_b"`
- **QEMU シミュレーション**: `SDKCONFIG_DEFAULTS="sdkconfig.defaults;sdkconfig.qemu"`

---

## 3. FreeRTOS タスク設計

スレッド間共有データ（`GamepadState`, 目標速度指令, `ShooterCommand`, `DriveFeedback`, 自己位置 $(x, y, \theta)$）は Mutex / Queue で保護する。

| タスク | 周期 | 優先度 | 主な責務 |
| :--- | :---: | :---: | :--- |
| **TASK 1** | 20ms | 中 | 通信・入力受信（PS5コントローラBLE受信・正規化、上位PC/カメラ認識結果受信、通信途絶タイムアウト監視） |
| **TASK 2** | 10ms | 高 | メイン制御・状態遷移（手動/自動モード判定・手動優先上書き、射出ステート遷移コマンド発行、異常時E-Stop実行） |
| **TASK 3** | 10ms | 最高 | HAL・アクチュエータ駆動（`IDriveBase::update()`, `IShooter::update()`, `ISensorSuite` 取得・オドメトリ更新） |
| **TASK 4** | 100ms | 低 | テレメトリ・デバッグ出力（UART / Wi-Fi UDP 経由で内部ステート・実測速度・異常ログ送信、QEMU検証兼用） |
