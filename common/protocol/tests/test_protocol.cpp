#include <cassert>
#include <cstdio>
#include <cstring>
#include <string>

#include "sweep_protocol/arm_uart.hpp"
#include "sweep_protocol/vision_packet.hpp"

using namespace sweep_protocol;

namespace {

VisionFieldPacket make_golden_packet() {
  VisionFieldPacket pkt{};
  pkt.magic = kVisionPacketMagic;
  pkt.seq = 0x1234U;
  pkt.robot_grid = 42U;
  pkt.robot_yaw = 192U;
  set_maze_walls(pkt, 0U, kWallNorth | kWallWest);
  set_maze_walls(pkt, 1U, kWallNorth | kWallEast);
  set_maze_walls(pkt, 42U, kWallSouth);
  set_maze_walls(pkt, 127U, kWallEast | kWallSouth);
  pkt.ball_count = 3U;
  pkt.ball_indices[0] = 5U;
  pkt.ball_indices[1] = 63U;
  pkt.ball_indices[2] = 127U;
  return pkt;
}

void test_vision_packet() {
  VisionFieldPacket pkt = make_golden_packet();
  uint8_t buf[kVisionPacketSize] = {0};
  assert(encode_vision_packet(pkt, buf));

  // Verify round-trip
  VisionFieldPacket decoded{};
  assert(decode_vision_packet(buf, decoded) == DecodeError::kOk);
  assert(decoded.magic == kVisionPacketMagic);
  assert(decoded.seq == 0x1234U);
  assert(decoded.robot_grid == 42U);
  assert(decoded.robot_yaw == 192U);
  assert(get_maze_walls(decoded, 0U) == (kWallNorth | kWallWest));
  assert(get_maze_walls(decoded, 1U) == (kWallNorth | kWallEast));
  assert(get_maze_walls(decoded, 42U) == kWallSouth);
  assert(get_maze_walls(decoded, 127U) == (kWallEast | kWallSouth));
  assert(decoded.ball_count == 3U);
  assert(decoded.ball_indices[0] == 5U);
  assert(decoded.ball_indices[1] == 63U);
  assert(decoded.ball_indices[2] == 127U);

  // Corrupted magic -> kInvalidMagic
  uint8_t bad_magic[kVisionPacketSize];
  std::memcpy(bad_magic, buf, kVisionPacketSize);
  bad_magic[0] ^= 0xFFU;
  assert(decode_vision_packet(bad_magic, decoded) == DecodeError::kInvalidMagic);

  // Corrupted payload -> kCrcMismatch
  uint8_t bad_crc[kVisionPacketSize];
  std::memcpy(bad_crc, buf, kVisionPacketSize);
  bad_crc[10] ^= 0x01U;
  assert(decode_vision_packet(bad_crc, decoded) == DecodeError::kCrcMismatch);

  // Invalid robot_grid on encode
  VisionFieldPacket bad_grid = pkt;
  bad_grid.robot_grid = 128U;
  assert(!encode_vision_packet(bad_grid, buf));

  // Invalid ball_count on encode
  VisionFieldPacket bad_balls = pkt;
  bad_balls.ball_count = 7U;
  assert(!encode_vision_packet(bad_balls, buf));
}

void test_arm_uart() {
  char frame[kArmMaxFrameLen] = {0};
  ArmCommand cmd{};
  ArmCommand parsed_cmd{};

  cmd = {ArmCommandType::kGrab, 0U};
  assert(format_arm_command(cmd, frame, sizeof(frame)) == 6U);
  assert(std::strcmp(frame, "$GRAB\n") == 0);
  assert(parse_arm_command(frame, parsed_cmd));
  assert(parsed_cmd.type == ArmCommandType::kGrab);

  cmd = {ArmCommandType::kThrow, 85U};
  assert(format_arm_command(cmd, frame, sizeof(frame)) > 0U);
  assert(std::strcmp(frame, "$THROW,85\n") == 0);
  assert(parse_arm_command(frame, parsed_cmd));
  assert(parsed_cmd.type == ArmCommandType::kThrow);
  assert(parsed_cmd.throw_power == 85U);

  cmd = {ArmCommandType::kThrow, 101U};
  assert(format_arm_command(cmd, frame, sizeof(frame)) == 0U);
  assert(!parse_arm_command("$THROW,101\n", parsed_cmd));
  assert(!parse_arm_command("$THROW,-1\n", parsed_cmd));

  assert(parse_arm_command("$HOME\n", parsed_cmd) && parsed_cmd.type == ArmCommandType::kHome);
  assert(parse_arm_command("$STATUS?\n", parsed_cmd) &&
         parsed_cmd.type == ArmCommandType::kStatusQuery);

  ArmResponse resp{};
  ArmResponse parsed_resp{};
  resp.type = ArmResponseType::kAck;
  assert(format_arm_response(resp, frame, sizeof(frame)) > 0U);
  assert(std::strcmp(frame, "$ACK\n") == 0);
  assert(parse_arm_response(frame, parsed_resp) && parsed_resp.type == ArmResponseType::kAck);

  assert(parse_arm_response("$DONE,GRAB_SUCCESS\n", parsed_resp) &&
         parsed_resp.type == ArmResponseType::kDoneGrabSuccess);
  assert(parse_arm_response("$DONE,GRAB_EMPTY\n", parsed_resp) &&
         parsed_resp.type == ArmResponseType::kDoneGrabEmpty);
  assert(parse_arm_response("$DONE,THROW_OK\n", parsed_resp) &&
         parsed_resp.type == ArmResponseType::kDoneThrowOk);

  resp.type = ArmResponseType::kError;
  std::snprintf(resp.error_code, sizeof(resp.error_code), "OVERLOAD_01");
  assert(format_arm_response(resp, frame, sizeof(frame)) > 0U);
  assert(std::strcmp(frame, "$ERR,OVERLOAD_01\n") == 0);
  assert(parse_arm_response(frame, parsed_resp));
  assert(parsed_resp.type == ArmResponseType::kError);
  assert(std::strcmp(parsed_resp.error_code, "OVERLOAD_01") == 0);
  assert(!parse_arm_response("$ERR,\n", parsed_resp));
}

}  // namespace

int main(int argc, char** argv) {
  if (argc == 2 && std::strcmp(argv[1], "--dump-vector") == 0) {
    VisionFieldPacket pkt = make_golden_packet();
    uint8_t buf[kVisionPacketSize] = {0};
    assert(encode_vision_packet(pkt, buf));
    for (std::size_t i = 0; i < kVisionPacketSize; ++i) {
      std::printf("%02x", buf[i]);
    }
    std::printf("\n");
    return 0;
  }

  test_vision_packet();
  test_arm_uart();
  std::printf("C++ protocol tests passed (sizeof(VisionFieldPacket)=%zu)\n",
              sizeof(VisionFieldPacket));
  return 0;
}
