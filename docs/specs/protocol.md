# システム間通信プロトコル仕様

> **参照元**: Google Drive `Public/RoboSweep2027/` — `RoboSweep チームビルディング・開発環境・通信プロトコル検討.docx`
> **実装の単一ソース**: `common/protocol/`（変更時は PR と他パートメンバーのレビュー必須）

---

## 1. ビジョン俯瞰システム（Linux） ⇔ 走行ロボット本体（ESP32系）

- **通信方式**: 無線通信（Wi-Fi UDP / ESP-NOW / 920MHz帯特定小電力無線等、10〜20Hz）
- **姿勢認識**: 車体天面のデッドスペース等に小型 ArUco マーカー（20〜30mm角）を複数配置（ArUco Board方式）し、一部遮蔽時も中心座標と Yaw 角を算出可能にする。
- **エンディアン**: Little Endian（C/C++ および Python `<HHBB64sB6sH` で統一）
- **CRC16**: CRC16-CCITT-FALSE（多項式 `0x1021`、初期値 `0xFFFF`、最終 XOR `0x0000`、対象範囲: 先頭 77 Bytes = `magic` 〜 `ball_indices[5]`）
- **迷路壁パック**: 128 マス（16×8）× 4 bit = 64 Bytes（偶数マス `2k` = `maze_data[k] & 0x0F`、奇数マス `2k+1` = `(maze_data[k] >> 4) & 0x0F`、各4bit は `bit0=N, bit1=E, bit2=S, bit3=W`）
- **ペイロード（固定長バイナリ構造体 79 Bytes）**:

```c
#pragma pack(push, 1)
struct VisionFieldPacket {
  uint16_t magic;            // 固定マジックヘッダ 0x5357 ("SW") [offset 0, 2B]
  uint16_t seq;              // シーケンス番号                     [offset 2, 2B]
  uint8_t  robot_grid;       // ロボット現在マス (0-127)           [offset 4, 1B]
  uint8_t  robot_yaw;        // ロボット向きYaw角 (1byte量子化)    [offset 5, 1B]
  uint8_t  maze_data[64];    // 迷路壁情報 (128マス×4bitパック)    [offset 6, 64B]
  uint8_t  ball_count;       // 認識ボール数 (0-6)                 [offset 70, 1B]
  uint8_t  ball_indices[6];  // ボールが存在するマスインデックス   [offset 71, 6B]
  uint16_t crc16;            // エラー検知用CRC16-CCITT-FALSE      [offset 77, 2B]
}; // 計 79 Bytes (2+2+1+1+64+1+6+2 = 79)
#pragma pack(pop)
```

> **実装上の注意**:
> - C/C++ 側では `static_assert(sizeof(VisionFieldPacket) == 79)` および明示的な Little Endian シリアライズ/デシリアライズにより、パディングやホストエンディアン差を排除すること。
> - 受信時は `magic == 0x5357`、CRC16、`robot_grid < 128`、`ball_count <= 6`、有効ボールの `ball_indices[i] < 128` をすべて検証すること。

---

## 2. ロボット本体 ⇔ アーム部（マイコン分離構成時）

- **通信方式**: UART（TX/RX/GND 3線, 115200 bps, `$` 開始・`\n` 終端の ASCII テキスト）
- **本体 → アーム**:
  - `$GRAB\n`
  - `$THROW,<power>\n` (`power`: 0–100 の整数)
  - `$HOME\n`
  - `$STATUS?\n`
- **アーム → 本体**:
  - `$ACK\n`
  - `$DONE,GRAB_SUCCESS\n`
  - `$DONE,GRAB_EMPTY\n`
  - `$DONE,THROW_OK\n`
  - `$ERR,<code>\n`（`code`: 英数字・アンダースコアのエラーコード）
