"""Tests for sweep_common protocol packet framing and CRC calculation."""

import unittest
from sweep_common.protocol.packet_def import (
    SweepMsgType,
    calculate_crc16,
    pack_packet,
    unpack_packet,
)


class TestSweepProtocol(unittest.TestCase):

  def test_crc16_calculation(self):
    data = b"123456789"
    crc = calculate_crc16(data)
    self.assertIsInstance(crc, int)
    self.assertTrue(0 <= crc <= 0xFFFF)

  def test_packet_pack_and_unpack(self):
    payload = b"test_payload_data"
    seq = 42
    msg_type = SweepMsgType.BALL_LIST

    packet = pack_packet(msg_type, seq, payload)
    is_valid, out_msg_type, out_seq, out_payload = unpack_packet(packet)

    self.assertTrue(is_valid)
    self.assertEqual(out_msg_type, SweepMsgType.BALL_LIST)
    self.assertEqual(out_seq, 42)
    self.assertEqual(out_payload, payload)

  def test_corrupted_packet(self):
    payload = b"secure_data"
    packet = bytearray(pack_packet(SweepMsgType.COMMAND, 1, payload))
    # Corrupt one byte in payload
    packet[8] ^= 0xFF

    is_valid, _, _, _ = unpack_packet(bytes(packet))
    self.assertFalse(is_valid)


if __name__ == "__main__":
  unittest.main()
