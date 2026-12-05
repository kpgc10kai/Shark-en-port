import json
import struct
import unittest
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

from shark_port.bootimg import BootImageError, extract_kernel
from shark_port.engines import ProfileError, select_engine
from shark_port.payload import _read_payload


def _kernel(release: str) -> bytes:
    kernel = bytearray(0x80)
    kernel[0x38:0x3C] = b"ARM\x64"
    line = f"Linux version {release} test".encode()
    kernel[0x40 : 0x40 + len(line)] = line
    return bytes(kernel)


def _boot(kernel: bytes, header_version: int = 3) -> bytes:
    header = bytearray(4096)
    header[0:8] = b"ANDROID!"
    struct.pack_into("<I", header, 8, len(kernel))
    struct.pack_into("<I", header, 40, header_version)
    return bytes(header) + kernel


class BootImageTests(unittest.TestCase):
    def test_extracts_kernel_and_release(self) -> None:
        release = "6.12.69-android16-6-gtest-ab123-4k"
        with TemporaryDirectory() as td:
            path = Path(td) / "boot.img"
            path.write_bytes(_boot(_kernel(release)))
            image = extract_kernel(path)
        self.assertEqual(image.release, release)
        self.assertEqual(image.raw[0x38:0x3C], b"ARM\x64")
        self.assertEqual(len(image.boot_sha256), 64)

    def test_rejects_non_boot_image(self) -> None:
        with TemporaryDirectory() as td:
            path = Path(td) / "boot.img"
            path.write_bytes(b"not a boot image")
            with self.assertRaises(BootImageError):
                extract_kernel(path)

    def test_rejects_non_arm64_kernel(self) -> None:
        kernel = bytearray(_kernel("6.12.69-test"))
        kernel[0x38:0x3C] = b"XXXX"
        with TemporaryDirectory() as td:
            path = Path(td) / "boot.img"
            path.write_bytes(_boot(bytes(kernel)))
            with self.assertRaises(BootImageError):
                extract_kernel(path)


class PayloadTests(unittest.TestCase):
    def test_extracts_boot_from_payload(self) -> None:
        kernel = _kernel("6.12.58-test")
        boot = _boot(kernel)
        manifest = {
            "partitions": [
                {
                    "partition_name": "boot",
                    "new_partition_info": {"size": len(boot)},
                    "operations": [
                        {
                            "type": "REPLACE",
                            "dst_extents": [
                                {"start_block": 0, "num_blocks": (len(boot) + 4095) // 4096}
                            ],
                            "data": {"offset": 0, "size": len(boot)},
                        }
                    ],
                }
            ]
        }
        raw_manifest = json.dumps(manifest).encode()
        payload = (
            b"CrAU"
            + struct.pack(">Q", 2)
            + struct.pack(">Q", len(raw_manifest))
            + struct.pack(">I", 0)
            + raw_manifest
            + boot
        )
        self.assertEqual(_read_payload(payload), boot)

    def test_extracts_boot_from_ota_zip(self) -> None:
        boot = _boot(_kernel("6.12.58-test"))
        with TemporaryDirectory() as td:
            path = Path(td) / "ota.zip"
            with zipfile.ZipFile(path, "w") as zf:
                zf.writestr("boot.img", boot)
            image = extract_kernel(path)
        self.assertEqual(image.release, "6.12.58-test")


class EngineTests(unittest.TestCase):
    def test_selects_known_families(self) -> None:
        self.assertEqual(select_engine("6.1.157-test").name, "k61157")
        self.assertEqual(select_engine("6.12.58-test").name, "k61258")
        self.assertEqual(select_engine("6.12.30-test").name, "k61269")
        self.assertEqual(select_engine("6.6.118-test").name, "k66118")
        self.assertEqual(select_engine("6.18.21-test").name, "k61821")

    def test_rejects_unknown_family(self) -> None:
        with self.assertRaises(ProfileError):
            select_engine("4.14.186-test")


if __name__ == "__main__":
    unittest.main()
