"""sweep_common protocol definition and packet packing/unpacking."""

import enum
import struct
from typing import Optional, Tuple

SWEEP_PACKET_MAGIC = 0x5357  # 'S', 'W'
SWEEP_HEADER_FORMAT = "<H B H H"  # magic(uint16), msg_type(uint8), seq_num(uint16), payload_len(uint16)
SWEEP_HEADER_SIZE = struct.calcsize(SWEEP_HEADER_FORMAT)
SWEEP_CRC_SIZE = 2


class SweepMsgType(enum.IntEnum):
  COURSE_MAP = 0x01
  BALL_LIST = 0x02
  ROBOT_POSE = 0x03
  COMMAND = 0x10


class SweepCmdId(enum.IntEnum):
  START = 0x01
  STOP = 0x02
  RESET = 0x03
  CALIBRATE = 0x04


class SweepAgentState(enum.IntEnum):
  INIT = 0
  WAIT_START = 1
  SEARCH = 2
  CLAMP = 3
  TRANSPORT = 4
  UNCLAMP = 5
  FINISH = 6
  ERROR = 7


def calculate_crc16(data: bytes) -> int:
  """Calculate CRC-16-CCITT (Polynomial: 0x1021, Initial: 0xFFFF)."""
  crc = 0xFFFF
  for byte in data:
    crc ^= byte << 8
    for _ in range(8):
      if crc & 0x8000:
        crc = ((crc << 1) ^ 0x1021) & 0xFFFF
      else:
        crc = (crc << 1) & 0xFFFF
  return crc


def pack_packet(msg_type: SweepMsgType, seq_num: int, payload: bytes) -> bytes:
  """Packs a header, payload, and CRC-16 into a complete packet buffer."""
  header = struct.pack(
      SWEEP_HEADER_FORMAT,
      SWEEP_PACKET_MAGIC,
      int(msg_type),
      seq_num & 0xFFFF,
      len(payload) & 0xFFFF,
  )
  data_to_checksum = header + payload
  crc = calculate_crc16(data_to_checksum)
  return data_to_checksum + struct.pack("<H", crc)


def unpack_packet(packet_bytes: bytes) -> Tuple[bool, Optional[SweepMsgType], int, Optional[bytes]]:
  """Unpacks and validates a packet buffer.

  Returns:
      Tuple of (is_valid, msg_type, seq_num, payload)
  """
  min_size = SWEEP_HEADER_SIZE + SWEEP_CRC_SIZE
  if len(packet_bytes) < min_size:
    return False, None, 0, None

  data_len = len(packet_bytes) - SWEEP_CRC_SIZE
  received_crc = struct.unpack("<H", packet_bytes[data_len:])[0]
  calculated_crc = calculate_crc16(packet_bytes[:data_len])

  if received_crc != calculated_crc:
    return False, None, 0, None

  magic, msg_type_raw, seq_num, payload_len = struct.unpack(
      SWEEP_HEADER_FORMAT, packet_bytes[:SWEEP_HEADER_SIZE]
  )

  if magic != SWEEP_PACKET_MAGIC:
    return False, None, 0, None

  payload = packet_bytes[SWEEP_HEADER_SIZE : SWEEP_HEADER_SIZE + payload_len]
  if len(payload) != payload_len:
    return False, None, 0, None

  try:
    msg_type = SweepMsgType(msg_type_raw)
  except ValueError:
    msg_type = None

  return True, msg_type, seq_num, payload
