"""Regression coverage for G3 V2.0 three-report delayed ACK bootloaders."""
from __future__ import annotations

import struct
import unittest
from types import SimpleNamespace

from flasher.proto_g3 import (
    G3Flasher, G3ProtocolError, _BlockReplies, G3_CMD_BLOCK_V2, G3_CMD_PREPARE, G3_CMD_PROBE,
    G3_CMD_START, G3_RESP_PROBE_V2, G3_REPORT_SIZE,
    build_g3_frame, parse_g3_response,
)
from flasher.usb_transport import HidTransport


class ThreeReportPipeline(HidTransport):
    """Mock a bootloader whose ACK appears three legal OUT reports later."""

    def __init__(self):
        self.prepare, self.start = 0x01, 0x03
        self.events = []
        self.rx = []
        self.pending = None
        self.blocks = {}
        self.buf = bytearray()

    def _event(self, response):
        self.events.append(response)
        if len(self.events) > 3:
            self.rx.append(self.events.pop(0))

    def write_report(self, data):
        assert len(data) == G3_REPORT_SIZE
        if data == bytes(G3_REPORT_SIZE):
            return len(data)
        if self.pending is not None and data[0] == 0:
            self.buf.extend(data[1:])
            if len(self.buf) == 1024:
                idx, checksum = self.pending
                assert sum(self.buf) & 0xFFFFFFFF == checksum
                self.blocks[idx] = bytes(self.buf)
                self.buf.clear()
                self.pending = None
                self._event(build_g3_frame(0x09))
            return len(data)
        parsed = parse_g3_response(data)
        assert parsed is not None
        cmd, payload = parsed
        if cmd == G3_CMD_PROBE:
            self._event(build_g3_frame(G3_RESP_PROBE_V2, b"iT32\x00"))
        elif cmd == G3_CMD_PREPARE:
            self._event(build_g3_frame(self.prepare))
        elif cmd == G3_CMD_START:
            self._event(build_g3_frame(self.start))
        elif cmd == G3_CMD_BLOCK_V2:
            self.pending = struct.unpack_from(">II", payload)
            self.buf.clear()
        else:
            raise AssertionError(f"unexpected command 0x{cmd:02X}")
        return len(data)

    def read_report(self, timeout_ms=1000):
        return self.rx.pop(0) if self.rx else b""

    def close(self):
        pass


class ThreeReportPipelineTest(unittest.TestCase):
    def test_three_report_pipeline_writes_all_blocks(self):
        payload = bytes(range(256)) * 16
        fw = SimpleNamespace(
            payload=payload, filename="iT32_V1.18.bin",
            g3_is_v2_container=False, g3_container_name="",
        )
        tx = ThreeReportPipeline()
        result = G3Flasher(tx).flash(fw, v2_mode=True, device_id="iT32", force=True)
        self.assertEqual(result["bytes_sent"], len(payload))
        self.assertEqual(result["bytes_written"], 1024)
        self.assertEqual(b"".join(tx.blocks[i] for i in range(4)), payload)


    def test_setup_ack_cannot_confirm_another_phase(self):
        tx = ThreeReportPipeline()
        tx.prepare = 3
        fw = SimpleNamespace(payload=bytes(range(256)) * 16, filename="iT32_V1.18.bin",
                             g3_is_v2_container=False, g3_container_name="")
        with self.assertRaisesRegex(G3ProtocolError, "阶段错误"):
            G3Flasher(tx).flash(fw, v2_mode=True, device_id="iT32", force=True)

    def test_bank_echo_and_fixed_status_cannot_change_mid_session(self):
        for bank in (5, 0x15):
            replies = _BlockReplies(False, "", None, False)
            for i in range(258):
                replies.accept(i, bank if i >= 256 else 5, bytes(57))
            with self.assertRaises(G3ProtocolError):
                replies.accept(258, bank ^ 0x10, bytes(57))
        status = b"Godox".ljust(57, b"\x00")
        replies = _BlockReplies(True, "iT30ProS", status, False)
        replies.accept(0, 5, status)
        with self.assertRaises(G3ProtocolError):
            replies.accept(1, 5, bytes(57))
        numbered = _BlockReplies(True, "iT32", None, False)
        numbered.accept(0, 9, bytes(57))
        numbered.accept(1, 9, (1).to_bytes(4, "big") + bytes(53))
        with self.assertRaises(G3ProtocolError):
            numbered.accept(2, 9, bytes(57))

    def test_legacy_repeated_status_ack_does_not_look_like_block_zero_sequence(self):
        replies = _BlockReplies(False, "", None, False)
        status = b"LEGACY-STATUS".ljust(57, b"\x00")
        replies.accept(0, 5, status)
        replies.accept(1, 5, status)
        replies.accept(2, 5, status)
        self.assertTrue(replies.legacy_opaque)

    def test_legacy_non_repeated_ack_still_checks_sequence(self):
        replies = _BlockReplies(False, "", None, False)
        replies.accept(0, 5, b"first".ljust(57, b"\x00"))
        with self.assertRaisesRegex(G3ProtocolError, "序号不符"):
            replies.accept(1, 5, b"second".ljust(57, b"\x00"))


if __name__ == "__main__":
    unittest.main()
