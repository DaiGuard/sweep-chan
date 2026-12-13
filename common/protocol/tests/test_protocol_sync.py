"""Unit and C++ <-> Python cross-language verification tests for common/protocol/."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROTO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROTO_ROOT / "python"))

from sweep_protocol import (  # noqa: E402
    VISION_PACKET_MAGIC,
    VISION_PACKET_SIZE,
    WALL_EAST,
    WALL_NORTH,
    WALL_SOUTH,
    WALL_WEST,
    ArmCommand,
    ArmCommandType,
    ArmResponse,
    ArmResponseType,
    ProtocolError,
    VisionFieldPacket,
    decode_vision_packet,
    encode_vision_packet,
    format_arm_command,
    format_arm_response,
    get_maze_walls,
    parse_arm_command,
    parse_arm_response,
    set_maze_walls,
)


def make_golden_packet() -> VisionFieldPacket:
    pkt = VisionFieldPacket(
        seq=0x1234,
        robot_grid=42,
        robot_yaw=192,
        ball_count=3,
        ball_indices=[5, 63, 127, 0, 0, 0],
    )
    set_maze_walls(pkt, 0, WALL_NORTH | WALL_WEST)
    set_maze_walls(pkt, 1, WALL_NORTH | WALL_EAST)
    set_maze_walls(pkt, 42, WALL_SOUTH)
    set_maze_walls(pkt, 127, WALL_EAST | WALL_SOUTH)
    return pkt


class VisionPacketTests(unittest.TestCase):
    def test_packet_size_is_79(self) -> None:
        raw = encode_vision_packet(make_golden_packet())
        self.assertEqual(len(raw), 79)
        self.assertEqual(VISION_PACKET_SIZE, 79)

    def test_roundtrip_and_walls(self) -> None:
        raw = encode_vision_packet(make_golden_packet())
        dec = decode_vision_packet(raw)
        self.assertEqual(dec.magic, VISION_PACKET_MAGIC)
        self.assertEqual(dec.seq, 0x1234)
        self.assertEqual(dec.robot_grid, 42)
        self.assertEqual(dec.robot_yaw, 192)
        self.assertEqual(get_maze_walls(dec, 0), WALL_NORTH | WALL_WEST)
        self.assertEqual(get_maze_walls(dec, 1), WALL_NORTH | WALL_EAST)
        self.assertEqual(get_maze_walls(dec, 42), WALL_SOUTH)
        self.assertEqual(get_maze_walls(dec, 127), WALL_EAST | WALL_SOUTH)
        self.assertEqual(dec.ball_count, 3)
        self.assertEqual(dec.ball_indices[:3], [5, 63, 127])

    def test_rejects_bad_magic_and_crc(self) -> None:
        raw = bytearray(encode_vision_packet(make_golden_packet()))
        bad_magic = bytearray(raw)
        bad_magic[0] ^= 0xFF
        with self.assertRaises(ProtocolError):
            decode_vision_packet(bad_magic)

        bad_crc = bytearray(raw)
        bad_crc[10] ^= 0x01
        with self.assertRaises(ProtocolError):
            decode_vision_packet(bad_crc)

    def test_rejects_out_of_range(self) -> None:
        pkt = make_golden_packet()
        pkt.robot_grid = 128
        with self.assertRaises(ProtocolError):
            encode_vision_packet(pkt)

        pkt2 = make_golden_packet()
        pkt2.ball_count = 7
        with self.assertRaises(ProtocolError):
            encode_vision_packet(pkt2)

    def test_cpp_and_python_binary_exact_match(self) -> None:
        compiler = shutil.which("g++") or shutil.which("clang++")
        self.assertIsNotNone(compiler, "g++ or clang++ required for cross-language test")
        cpp_test = PROTO_ROOT / "tests" / "test_protocol.cpp"
        with tempfile.TemporaryDirectory(prefix="sweep_sync_") as tmpdir:
            bin_path = Path(tmpdir) / "test_protocol"
            subprocess.run(
                [
                    compiler,
                    "-std=c++17",
                    "-Wall",
                    "-Wextra",
                    "-Werror",
                    f"-I{PROTO_ROOT / 'include'}",
                    str(cpp_test),
                    "-o",
                    str(bin_path),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            cpp_hex = subprocess.check_output(
                [str(bin_path), "--dump-vector"], text=True
            ).strip()
            cpp_bytes = bytes.fromhex(cpp_hex)

        py_bytes = encode_vision_packet(make_golden_packet())
        self.assertEqual(len(cpp_bytes), 79)
        self.assertEqual(
            py_bytes,
            cpp_bytes,
            f"C++ and Python encoded bytes differ!\nPY : {py_bytes.hex()}\nCPP: {cpp_bytes.hex()}",
        )
        # Ensure Python decodes C++ output cleanly
        decoded = decode_vision_packet(cpp_bytes)
        self.assertEqual(decoded.seq, 0x1234)
        self.assertEqual(decoded.robot_grid, 42)


class ArmUartTests(unittest.TestCase):
    def test_commands_roundtrip(self) -> None:
        samples = [
            (ArmCommand(ArmCommandType.GRAB), "$GRAB\n"),
            (ArmCommand(ArmCommandType.THROW, 0), "$THROW,0\n"),
            (ArmCommand(ArmCommandType.THROW, 85), "$THROW,85\n"),
            (ArmCommand(ArmCommandType.THROW, 100), "$THROW,100\n"),
            (ArmCommand(ArmCommandType.HOME), "$HOME\n"),
            (ArmCommand(ArmCommandType.STATUS_QUERY), "$STATUS?\n"),
        ]
        for cmd, expected in samples:
            self.assertEqual(format_arm_command(cmd), expected)
            self.assertEqual(parse_arm_command(expected), cmd)

        for invalid in ("$THROW,101\n", "$THROW,-1\n", "GRAB\n", "$GRAB", "$UNKNOWN\n"):
            with self.assertRaises(ValueError):
                parse_arm_command(invalid)

    def test_responses_roundtrip(self) -> None:
        samples = [
            (ArmResponse(ArmResponseType.ACK), "$ACK\n"),
            (ArmResponse(ArmResponseType.DONE_GRAB_SUCCESS), "$DONE,GRAB_SUCCESS\n"),
            (ArmResponse(ArmResponseType.DONE_GRAB_EMPTY), "$DONE,GRAB_EMPTY\n"),
            (ArmResponse(ArmResponseType.DONE_THROW_OK), "$DONE,THROW_OK\n"),
            (ArmResponse(ArmResponseType.ERROR, "OVERLOAD_01"), "$ERR,OVERLOAD_01\n"),
        ]
        for resp, expected in samples:
            self.assertEqual(format_arm_response(resp), expected)
            self.assertEqual(parse_arm_response(expected), resp)

        for invalid in ("$ERR,\n", "$ERR,BAD CODE\n", "$DONE,UNKNOWN\n", "ACK\n"):
            with self.assertRaises(ValueError):
                parse_arm_response(invalid)


if __name__ == "__main__":
    unittest.main()
