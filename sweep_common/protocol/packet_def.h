#ifndef SWEEP_COMMON_PROTOCOL_PACKET_DEF_H_
#define SWEEP_COMMON_PROTOCOL_PACKET_DEF_H_

#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>

#ifdef __cplusplus
extern "C" {
#endif

// Magic bytes: ASCII 'S', 'W' (0x53, 0x57)
#define SWEEP_PACKET_MAGIC 0x5357

// Message Types
typedef enum {
  SWEEP_MSG_COURSE_MAP = 0x01,  // 迷路壁情報 (16x8セル)
  SWEEP_MSG_BALL_LIST  = 0x02,  // ボール座標リスト
  SWEEP_MSG_ROBOT_POSE = 0x03,  // ロボット位置・姿勢・状態
  SWEEP_MSG_COMMAND    = 0x10   // 開始/停止/リセットコマンド
} SweepMsgType;

// Command IDs
typedef enum {
  SWEEP_CMD_START       = 0x01,
  SWEEP_CMD_STOP        = 0x02,
  SWEEP_CMD_RESET       = 0x03,
  SWEEP_CMD_CALIBRATE   = 0x04
} SweepCmdId;

// Agent States
typedef enum {
  SWEEP_AGENT_STATE_INIT       = 0,
  SWEEP_AGENT_STATE_WAIT_START = 1,
  SWEEP_AGENT_STATE_SEARCH     = 2,
  SWEEP_AGENT_STATE_CLAMP      = 3,
  SWEEP_AGENT_STATE_TRANSPORT  = 4,
  SWEEP_AGENT_STATE_UNCLAMP    = 5,
  SWEEP_AGENT_STATE_FINISH     = 6,
  SWEEP_AGENT_STATE_ERROR      = 7
} SweepAgentState;

// Packet Header (Packed, 7 bytes)
#pragma pack(push, 1)
typedef struct {
  uint16_t magic;        // 0x5357 ('S', 'W')
  uint8_t  msg_type;     // SweepMsgType
  uint16_t seq_num;      // Sequence number
  uint16_t payload_len;  // Payload byte length
} SweepPacketHeader;
#pragma pack(pop)

#define SWEEP_HEADER_SIZE (sizeof(SweepPacketHeader))
#define SWEEP_CRC_SIZE    2
#define SWEEP_MAX_PACKET_SIZE 1024

/**
 * @brief Calculate CRC-16-CCITT (Polynomial: 0x1021, Initial: 0xFFFF)
 * 
 * @param data Pointer to input data buffer
 * @param length Length of data in bytes
 * @return Calculated 16-bit CRC checksum
 */
static inline uint16_t sweep_calculate_crc16(const uint8_t *data, size_t length) {
  uint16_t crc = 0xFFFF;
  for (size_t i = 0; i < length; ++i) {
    crc ^= (uint16_t)data[i] << 8;
    for (int bit = 0; bit < 8; ++bit) {
      if (crc & 0x8000) {
        crc = (crc << 1) ^ 0x1021;
      } else {
        crc = crc << 1;
      }
    }
  }
  return crc;
}

#ifdef __cplusplus
}
#endif

#endif  // SWEEP_COMMON_PROTOCOL_PACKET_DEF_H_
