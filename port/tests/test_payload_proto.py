import struct
import unittest

from shark_port.payload import _read_payload


def _varint(value: int) -> bytes:
    out = bytearray()
    while True:
        b = value & 0x7F
        value >>= 7
        out.append(b | (0x80 if value else 0))
        if not value:
            return bytes(out)


def _field(number: int, wire: int, value: bytes | int) -> bytes:
    key = _varint((number << 3) | wire)
    if wire == 0:
        return key + _varint(int(value))
    if wire == 2:
        return key + _varint(len(value)) + value
    raise ValueError(wire)


def _extent(start: int, count: int) -> bytes:
    return _field(1, 0, start) + _field(2, 0, count)


def _payload(boot: bytes) -> bytes:
    block = 4096
    op = (
        _field(1, 0, 0)
        + _field(2, 0, 0)
        + _field(3, 0, len(boot))
        + _field(6, 2, _extent(0, (len(boot) + block - 1) // block))
    )
    partition = (
        _field(1, 2, b"boot")
        + _field(7, 2, _field(1, 0, len(boot)))
        + _field(8, 2, op)
    )
    manifest = _field(3, 0, block) + _field(13, 2, partition)
    header = b"CrAU" + struct.pack(">Q", 2) + struct.pack(">Q", len(manifest))
    return header + struct.pack(">I", 0) + manifest + boot


class ProtoPayloadTests(unittest.TestCase):
    def test_extracts_boot_from_protobuf_manifest(self) -> None:
        boot = b"ANDROID!" + b"\0" * 5000
        self.assertEqual(_read_payload(_payload(boot)), boot)


if __name__ == "__main__":
    unittest.main()
