# sweep_common

RoboSweep システムにおける `sweep_agent`（走行ロボット）と `sweep_eye`（俯瞰監視装置）間の共通仕様・プロトコル・規格定義パッケージです。

---

## 収録内容

- **[protocol/](file:///home/dai_guard/Workspaces/sweep-chan/sweep_common/protocol)**: WiFi 通信プロトコル仕様およびシリアライザ/デシリアライザ
  - `packet_def.h`: C++ (ESP-IDF) 用バイナリヘッダ・パケット構造体・CRC-16-CCITT 計算定義
  - `packet_def.py`: Python (Raspberry Pi 4) 用バイナリヘッダ・パケットパース・CRC-16-CCITT 計算定義
- **docs/**: コース規格、共通座標系、競技ルール仕様書

---

## プロトコル仕様概要 (UDP + MessagePack + CRC-16)

競技会場の過密な WiFi (2.4GHz) 環境下での低遅延・高信頼データ通信を実現するため、固定バイナリヘッダ + MessagePack ペイロード + CRC-16-CCITT によるフレーミングを採用しています。

### パケット構造

```text
+-----------------------+----------+----------------+-------------------+------------------------------+--------------------+
| Magic (2B: 0x53 0x57) | MsgType  | SeqNum (uint16)| PayloadLen(uint16)| MessagePack Payload (可変長) | CRC-16-CCITT (2B)  |
+-----------------------+----------+----------------+-------------------+------------------------------+--------------------+
```

- **Magic**: `0x5357` (ASCII 'S', 'W')
- **MsgType**:
  - `0x01`: `CourseMapMsg` (迷路壁データ: 16×8 セルの壁ビットフラグ)
  - `0x02`: `BallListMsg` (ボール位置・状態リスト)
  - `0x03`: `RobotPoseMsg` (ロボット位置・姿勢・ステータス)
  - `0x10`: `CommandMsg` (競技開始・停止・キャリブレーション信号)
- **SeqNum**: パケット連番 (ドロップ検出用)
- **PayloadLen**: MessagePack データのバイトサイズ
- **Payload**: MessagePack バイナリデータ
- **CRC-16**: 多項式 `0x1021` (初期値 `0xFFFF`)。ヘッダ先頭からペイロード末尾までの全バイトを対象に計算
