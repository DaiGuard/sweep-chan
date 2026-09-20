# Firmware Development Rules (ESP-IDF / C++)

適用対象: `sweep_agent/firmware/`

## 技術スタック & 環境
- フレームワーク: ESP-IDF v5.x
- ターゲットMCU: ESP32-S3 (M5Stack CoreS3 Lite)
- 言語: C++17 / C++20 (Google C++ Style Guide 準拠)
- OS: FreeRTOS
- プロトコル連携: `sweep_common/protocol/` は `agent-protocol` が一元管理し、本コンポーネントは生成されたヘッダーを参照のみとする。

## 設計原則
1. **コア分離**:
   - Core 0: WiFi / 通信スタック (LwIP), `CommTask` (UDP+MessagePack+CRC)
   - Core 1: リアルタイム制御 (壁センサADC, `Roller485 Lite` RS485制御, ナビゲーション, カメラ)
2. **メモリ & パフォーマンス**:
   - ヒープ断片化を避けるため、FreeRTOS のリアルタイムループ内での頻繁な動的メモリ確保 (`malloc`, `new`, `std::string` の動的伸長) を禁止。
   - パケット送受信バッファは静的領域または再利用可能な固定長バッファを使用する。
3. **フェイルセーフ**:
   - 通信途絶時 (1秒以上不通) は自動的に「縮退自律モード」へ移行し、内蔵壁センサとエンコーダのみで安全に迷路探索を継続すること。
   - バッテリー低下時 (6.8V以下) は走行を停止し、安全待機状態へ遷移すること。
