#pragma once

#include <cstddef>
#include <cstdint>
#include <cstring>

namespace sweep_protocol {

inline constexpr uint16_t kVisionPacketMagic = 0x5357U;  // "SW"
inline constexpr std::size_t kVisionPacketSize = 79U;
inline constexpr std::size_t kVisionPayloadWithoutCrc = 77U;
inline constexpr std::size_t kMazeCellCount = 128U;  // 16 x 8 grid
inline constexpr std::size_t kMazeDataBytes = 64U;   // 128 cells * 4-bit packed
inline constexpr std::size_t kMaxBallCount = 6U;

// Wall bit flags for each 4-bit cell nibble
inline constexpr uint8_t kWallNorth = 0x01U;
inline constexpr uint8_t kWallEast = 0x02U;
inline constexpr uint8_t kWallSouth = 0x04U;
inline constexpr uint8_t kWallWest = 0x08U;

#pragma pack(push, 1)
struct VisionFieldPacket {
  uint16_t magic;            // 0x5357 ("SW")                 [offset 0, 2B]
  uint16_t seq;              // Sequence number               [offset 2, 2B]
  uint8_t robot_grid;        // Robot cell index (0-127)      [offset 4, 1B]
  uint8_t robot_yaw;         // Quantized yaw (0-255)         [offset 5, 1B]
  uint8_t maze_data[64];     // Maze walls (128 * 4-bit)      [offset 6, 64B]
  uint8_t ball_count;        // Detected ball count (0-6)     [offset 70, 1B]
  uint8_t ball_indices[6];   // Ball cell indices (0-127)     [offset 71, 6B]
  uint16_t crc16;            // CRC16-CCITT-FALSE             [offset 77, 2B]
};
#pragma pack(pop)

static_assert(sizeof(VisionFieldPacket) == kVisionPacketSize,
              "VisionFieldPacket must be exactly 79 bytes");
static_assert(offsetof(VisionFieldPacket, magic) == 0U, "magic offset mismatch");
static_assert(offsetof(VisionFieldPacket, seq) == 2U, "seq offset mismatch");
static_assert(offsetof(VisionFieldPacket, robot_grid) == 4U, "robot_grid offset mismatch");
static_assert(offsetof(VisionFieldPacket, robot_yaw) == 5U, "robot_yaw offset mismatch");
static_assert(offsetof(VisionFieldPacket, maze_data) == 6U, "maze_data offset mismatch");
static_assert(offsetof(VisionFieldPacket, ball_count) == 70U, "ball_count offset mismatch");
static_assert(offsetof(VisionFieldPacket, ball_indices) == 71U, "ball_indices offset mismatch");
static_assert(offsetof(VisionFieldPacket, crc16) == 77U, "crc16 offset mismatch");

enum class DecodeError : uint8_t {
  kOk = 0,
  kInvalidMagic,
  kCrcMismatch,
  kInvalidRobotGrid,
  kInvalidBallCount,
  kInvalidBallIndex,
};

inline uint16_t crc16_ccitt_false(const uint8_t* data, std::size_t length) {
  uint16_t crc = 0xFFFFU;
  for (std::size_t i = 0; i < length; ++i) {
    crc ^= static_cast<uint16_t>(data[i]) << 8U;
    for (int bit = 0; bit < 8; ++bit) {
      if ((crc & 0x8000U) != 0U) {
        crc = static_cast<uint16_t>((crc << 1U) ^ 0x1021U);
      } else {
        crc = static_cast<uint16_t>(crc << 1U);
      }
    }
  }
  return crc;
}

inline void write_u16_le(uint8_t* dst, uint16_t val) {
  dst[0] = static_cast<uint8_t>(val & 0xFFU);
  dst[1] = static_cast<uint8_t>((val >> 8U) & 0xFFU);
}

inline uint16_t read_u16_le(const uint8_t* src) {
  return static_cast<uint16_t>(static_cast<uint16_t>(src[0]) |
                               (static_cast<uint16_t>(src[1]) << 8U));
}

inline uint8_t get_maze_walls(const VisionFieldPacket& pkt, std::size_t cell_index) {
  if (cell_index >= kMazeCellCount) {
    return 0U;
  }
  const uint8_t packed = pkt.maze_data[cell_index / 2U];
  return (cell_index % 2U == 0U) ? static_cast<uint8_t>(packed & 0x0FU)
                                 : static_cast<uint8_t>((packed >> 4U) & 0x0FU);
}

inline bool set_maze_walls(VisionFieldPacket& pkt, std::size_t cell_index, uint8_t walls) {
  if (cell_index >= kMazeCellCount) {
    return false;
  }
  const uint8_t nibble = static_cast<uint8_t>(walls & 0x0FU);
  uint8_t& slot = pkt.maze_data[cell_index / 2U];
  if (cell_index % 2U == 0U) {
    slot = static_cast<uint8_t>((slot & 0xF0U) | nibble);
  } else {
    slot = static_cast<uint8_t>((slot & 0x0FU) | static_cast<uint8_t>(nibble << 4U));
  }
  return true;
}

inline bool encode_vision_packet(const VisionFieldPacket& pkt,
                                 uint8_t out[kVisionPacketSize]) {
  if (pkt.robot_grid >= kMazeCellCount || pkt.ball_count > kMaxBallCount) {
    return false;
  }
  for (std::size_t i = 0; i < pkt.ball_count; ++i) {
    if (pkt.ball_indices[i] >= kMazeCellCount) {
      return false;
    }
  }

  write_u16_le(out + 0U, kVisionPacketMagic);
  write_u16_le(out + 2U, pkt.seq);
  out[4] = pkt.robot_grid;
  out[5] = pkt.robot_yaw;
  std::memcpy(out + 6U, pkt.maze_data, kMazeDataBytes);
  out[70] = pkt.ball_count;
  std::memcpy(out + 71U, pkt.ball_indices, kMaxBallCount);
  const uint16_t crc = crc16_ccitt_false(out, kVisionPayloadWithoutCrc);
  write_u16_le(out + 77U, crc);
  return true;
}

inline DecodeError decode_vision_packet(const uint8_t in[kVisionPacketSize],
                                        VisionFieldPacket& out) {
  const uint16_t magic = read_u16_le(in + 0U);
  if (magic != kVisionPacketMagic) {
    return DecodeError::kInvalidMagic;
  }

  const uint16_t expected_crc = crc16_ccitt_false(in, kVisionPayloadWithoutCrc);
  const uint16_t actual_crc = read_u16_le(in + 77U);
  if (actual_crc != expected_crc) {
    return DecodeError::kCrcMismatch;
  }

  const uint8_t robot_grid = in[4];
  if (robot_grid >= kMazeCellCount) {
    return DecodeError::kInvalidRobotGrid;
  }

  const uint8_t ball_count = in[70];
  if (ball_count > kMaxBallCount) {
    return DecodeError::kInvalidBallCount;
  }

  for (std::size_t i = 0; i < ball_count; ++i) {
    if (in[71U + i] >= kMazeCellCount) {
      return DecodeError::kInvalidBallIndex;
    }
  }

  out.magic = magic;
  out.seq = read_u16_le(in + 2U);
  out.robot_grid = robot_grid;
  out.robot_yaw = in[5];
  std::memcpy(out.maze_data, in + 6U, kMazeDataBytes);
  out.ball_count = ball_count;
  std::memcpy(out.ball_indices, in + 71U, kMaxBallCount);
  out.crc16 = actual_crc;
  return DecodeError::kOk;
}

}  // namespace sweep_protocol
