#pragma once

#include <cctype>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string_view>

namespace sweep_protocol {

inline constexpr uint32_t kArmUartBaudrate = 115200U;
inline constexpr uint8_t kArmThrowPowerMax = 100U;
inline constexpr std::size_t kArmMaxFrameLen = 64U;

enum class ArmCommandType : uint8_t {
  kInvalid = 0,
  kGrab,
  kThrow,
  kHome,
  kStatusQuery,
};

struct ArmCommand {
  ArmCommandType type = ArmCommandType::kInvalid;
  uint8_t throw_power = 0U;  // Valid when type == kThrow (0..100)
};

enum class ArmResponseType : uint8_t {
  kInvalid = 0,
  kAck,
  kDoneGrabSuccess,
  kDoneGrabEmpty,
  kDoneThrowOk,
  kError,
};

struct ArmResponse {
  ArmResponseType type = ArmResponseType::kInvalid;
  char error_code[32] = {0};  // Valid when type == kError
};

inline std::size_t format_arm_command(const ArmCommand& cmd, char* out, std::size_t out_size) {
  if (out == nullptr || out_size == 0U) {
    return 0U;
  }
  int n = 0;
  switch (cmd.type) {
    case ArmCommandType::kGrab:
      n = std::snprintf(out, out_size, "$GRAB\n");
      break;
    case ArmCommandType::kThrow:
      if (cmd.throw_power > kArmThrowPowerMax) {
        return 0U;
      }
      n = std::snprintf(out, out_size, "$THROW,%u\n", static_cast<unsigned>(cmd.throw_power));
      break;
    case ArmCommandType::kHome:
      n = std::snprintf(out, out_size, "$HOME\n");
      break;
    case ArmCommandType::kStatusQuery:
      n = std::snprintf(out, out_size, "$STATUS?\n");
      break;
    default:
      return 0U;
  }
  if (n <= 0 || static_cast<std::size_t>(n) >= out_size) {
    return 0U;
  }
  return static_cast<std::size_t>(n);
}

inline bool parse_arm_command(std::string_view frame, ArmCommand& out) {
  out = ArmCommand{};
  if (frame.size() < 2U || frame.front() != '$' || frame.back() != '\n') {
    return false;
  }
  std::string_view body = frame.substr(1U, frame.size() - 2U);
  if (body == "GRAB") {
    out.type = ArmCommandType::kGrab;
    return true;
  }
  if (body == "HOME") {
    out.type = ArmCommandType::kHome;
    return true;
  }
  if (body == "STATUS?") {
    out.type = ArmCommandType::kStatusQuery;
    return true;
  }
  constexpr std::string_view kThrowPrefix = "THROW,";
  if (body.size() > kThrowPrefix.size() && body.substr(0U, kThrowPrefix.size()) == kThrowPrefix) {
    std::string_view val_str = body.substr(kThrowPrefix.size());
    if (val_str.empty() || val_str.size() > 3U) {
      return false;
    }
    unsigned value = 0U;
    for (char ch : val_str) {
      if (!std::isdigit(static_cast<unsigned char>(ch))) {
        return false;
      }
      value = value * 10U + static_cast<unsigned>(ch - '0');
    }
    if (value > kArmThrowPowerMax) {
      return false;
    }
    out.type = ArmCommandType::kThrow;
    out.throw_power = static_cast<uint8_t>(value);
    return true;
  }
  return false;
}

inline std::size_t format_arm_response(const ArmResponse& resp, char* out, std::size_t out_size) {
  if (out == nullptr || out_size == 0U) {
    return 0U;
  }
  int n = 0;
  switch (resp.type) {
    case ArmResponseType::kAck:
      n = std::snprintf(out, out_size, "$ACK\n");
      break;
    case ArmResponseType::kDoneGrabSuccess:
      n = std::snprintf(out, out_size, "$DONE,GRAB_SUCCESS\n");
      break;
    case ArmResponseType::kDoneGrabEmpty:
      n = std::snprintf(out, out_size, "$DONE,GRAB_EMPTY\n");
      break;
    case ArmResponseType::kDoneThrowOk:
      n = std::snprintf(out, out_size, "$DONE,THROW_OK\n");
      break;
    case ArmResponseType::kError:
      if (resp.error_code[0] == '\0') {
        return 0U;
      }
      n = std::snprintf(out, out_size, "$ERR,%s\n", resp.error_code);
      break;
    default:
      return 0U;
  }
  if (n <= 0 || static_cast<std::size_t>(n) >= out_size) {
    return 0U;
  }
  return static_cast<std::size_t>(n);
}

inline bool parse_arm_response(std::string_view frame, ArmResponse& out) {
  out = ArmResponse{};
  if (frame.size() < 2U || frame.front() != '$' || frame.back() != '\n') {
    return false;
  }
  std::string_view body = frame.substr(1U, frame.size() - 2U);
  if (body == "ACK") {
    out.type = ArmResponseType::kAck;
    return true;
  }
  if (body == "DONE,GRAB_SUCCESS") {
    out.type = ArmResponseType::kDoneGrabSuccess;
    return true;
  }
  if (body == "DONE,GRAB_EMPTY") {
    out.type = ArmResponseType::kDoneGrabEmpty;
    return true;
  }
  if (body == "DONE,THROW_OK") {
    out.type = ArmResponseType::kDoneThrowOk;
    return true;
  }
  constexpr std::string_view kErrPrefix = "ERR,";
  if (body.size() > kErrPrefix.size() && body.substr(0U, kErrPrefix.size()) == kErrPrefix) {
    std::string_view code = body.substr(kErrPrefix.size());
    if (code.empty() || code.size() >= sizeof(out.error_code)) {
      return false;
    }
    for (char ch : code) {
      if (!(std::isalnum(static_cast<unsigned char>(ch)) || ch == '_')) {
        return false;
      }
    }
    out.type = ArmResponseType::kError;
    std::memcpy(out.error_code, code.data(), code.size());
    out.error_code[code.size()] = '\0';
    return true;
  }
  return false;
}

}  // namespace sweep_protocol
