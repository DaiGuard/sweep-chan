# Protocol Development Rules (sweep_common/protocol)

適用対象: `sweep_common/protocol/`, `sweep_common/tests/`

## 技術スタック & 環境
- 言語: C++17 / C++20, Python 3.10+
- 通信プロトコル: UDP + MessagePack + CRC-16-CCITT
- パケットヘッダー: 7 bytes packed (`magic: 0x5357`, `msg_type`, `seq_num`, `payload_len`)

## 設計原則
1. **双方向コード整合性の厳守**:
   - C++ ヘッダー (`packet_def.h`) と Python モジュール (`packet_def.py`) のメッセージID、列挙型、構造体フィールド順、型サイズを完全に一致させること。
2. **パッキング & エンディアン**:
   - ヘッダー構造体は `#pragma pack(push, 1)`（Python 側は `struct.pack('<HBH H', ...)` 等のリトルエンディアン）で厳密にパッキングすること。
3. **CRC-16 計算の一貫性**:
   - 多項式 `0x1021`, 初期値 `0xFFFF` の CRC-16-CCITT アルゴリズムを双方で完全に同一に実装すること。
4. **自動テストの義務化**:
   - 新規パケット追加時は、C++ と Python の双方でパケットのシリアライズ・デシリアライズ、CRC検証を行う単体テストを追加・実行すること。
