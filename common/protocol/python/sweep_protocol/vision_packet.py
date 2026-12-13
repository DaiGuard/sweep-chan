"""VisionFieldPacket (79 Bytes + CRC16-CCITT-FALSE) binary codec."""

from __future__ import annotations

import struct
from dataclasses import dataclass, field

VISION_PACKET_MAGIC = 0x5357  # "SW"
VISION_PACKET_FORMAT = "<HHBB64sB6sH"
VISION_PACKET_SIZE = struct.calcsize(VISION_PACKET_FORMAT)
VISION_PAYLOAD_WITHOUT_CRC = 77
MAZE_CELL_COUNT = 128
MAZE_DATA_BYTES = 64
MAX_BALL_COUNT = 6

WALL_NORTH = 0x01
WALL_EAST = 0x02
WALL_SOUTH = 0x04
WALL_WEST = 0x08

assert VISION_PACKET_SIZE == 79, f"Expected 79 bytes, got {VISION_PACKET_SIZE}"


class ProtocolError(ValueError):
    """Raised when a packet fails magic, CRC16, or range validation."""


def crc16_ccitt_false(data: bytes | bytearray | memoryview) -> int:
    """Compute CRC16-CCITT-FALSE (poly=0x1021, init=0xFFFF, xorout=0x0000)."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


@dataclass
class VisionFieldPacket:
    seq: int = 0
    robot_grid: int = 0
    robot_yaw: int = 0
    maze_data: bytearray = field(default_factory=lambda: bytearray(MAZE_DATA_BYTES))
    ball_count: int = 0
    ball_indices: list[int] = field(default_factory=lambda: [0] * MAX_BALL_COUNT)
    magic: int = VISION_PACKET_MAGIC
    crc16: int = 0


def get_maze_walls(pkt: VisionFieldPacket, cell_index: int) -> int:
    if not (0 <= cell_index < MAZE_CELL_COUNT):
        raise ValueError(f"cell_index out of range: {cell_index}")
    packed = pkt.maze_data[cell_index // 2]
    return (packed & 0x0F) if (cell_index % 2 == 0) else ((packed >> 4) & 0x0F)


def set_maze_walls(pkt: VisionFieldPacket, cell_index: int, walls: int) -> None:
    if not (0 <= cell_index < MAZE_CELL_COUNT):
        raise ValueError(f"cell_index out of range: {cell_index}")
    nibble = walls & 0x0F
    idx = cell_index // 2
    if cell_index % 2 == 0:
        pkt.maze_data[idx] = (pkt.maze_data[idx] & 0xF0) | nibble
    else:
        pkt.maze_data[idx] = (pkt.maze_data[idx] & 0x0F) | (nibble << 4)


def encode_vision_packet(pkt: VisionFieldPacket) -> bytes:
    if not (0 <= pkt.seq <= 0xFFFF):
        raise ProtocolError(f"seq out of range: {pkt.seq}")
    if not (0 <= pkt.robot_grid < MAZE_CELL_COUNT):
        raise ProtocolError(f"robot_grid out of range: {pkt.robot_grid}")
    if not (0 <= pkt.robot_yaw <= 0xFF):
        raise ProtocolError(f"robot_yaw out of range: {pkt.robot_yaw}")
    if len(pkt.maze_data) != MAZE_DATA_BYTES:
        raise ProtocolError(f"maze_data must be {MAZE_DATA_BYTES} bytes, got {len(pkt.maze_data)}")
    if not (0 <= pkt.ball_count <= MAX_BALL_COUNT):
        raise ProtocolError(f"ball_count out of range: {pkt.ball_count}")

    balls = list(pkt.ball_indices)
    if len(balls) < MAX_BALL_COUNT:
        balls.extend([0] * (MAX_BALL_COUNT - len(balls)))
    elif len(balls) > MAX_BALL_COUNT:
        raise ProtocolError(f"ball_indices must have at most {MAX_BALL_COUNT} entries")

    for i in range(pkt.ball_count):
        if not (0 <= balls[i] < MAZE_CELL_COUNT):
            raise ProtocolError(f"ball_indices[{i}] out of range: {balls[i]}")

    body = struct.pack(
        "<HHBB64sB6s",
        VISION_PACKET_MAGIC,
        pkt.seq,
        pkt.robot_grid,
        pkt.robot_yaw,
        bytes(pkt.maze_data),
        pkt.ball_count,
        bytes(balls),
    )
    crc = crc16_ccitt_false(body)
    return body + struct.pack("<H", crc)


def decode_vision_packet(raw: bytes | bytearray | memoryview) -> VisionFieldPacket:
    if len(raw) != VISION_PACKET_SIZE:
        raise ProtocolError(f"Expected {VISION_PACKET_SIZE} bytes, got {len(raw)}")

    magic, seq, robot_grid, robot_yaw, maze_bytes, ball_count, ball_bytes, actual_crc = (
        struct.unpack(VISION_PACKET_FORMAT, raw)
    )
    if magic != VISION_PACKET_MAGIC:
        raise ProtocolError(f"Invalid magic: 0x{magic:04X}")

    expected_crc = crc16_ccitt_false(raw[:VISION_PAYLOAD_WITHOUT_CRC])
    if actual_crc != expected_crc:
        raise ProtocolError(f"CRC16 mismatch: expected 0x{expected_crc:04X}, got 0x{actual_crc:04X}")

    if robot_grid >= MAZE_CELL_COUNT:
        raise ProtocolError(f"robot_grid out of range: {robot_grid}")
    if ball_count > MAX_BALL_COUNT:
        raise ProtocolError(f"ball_count out of range: {ball_count}")

    ball_indices = list(ball_bytes)
    for i in range(ball_count):
        if ball_indices[i] >= MAZE_CELL_COUNT:
            raise ProtocolError(f"ball_indices[{i}] out of range: {ball_indices[i]}")

    return VisionFieldPacket(
        seq=seq,
        robot_grid=robot_grid,
        robot_yaw=robot_yaw,
        maze_data=bytearray(maze_bytes),
        ball_count=ball_count,
        ball_indices=ball_indices,
        magic=magic,
        crc16=actual_crc,
    )
