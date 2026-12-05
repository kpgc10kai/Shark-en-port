"""Android boot image extraction and kernel verification."""
from __future__ import annotations

import gzip
import hashlib
import lzma
import re
import struct
from dataclasses import dataclass
from pathlib import Path

try:
    import lz4.frame
except ImportError:  # pragma: no cover - dependency error path
    lz4 = None


class BootImageError(RuntimeError):
    pass


@dataclass
class KernelImage:
    raw: bytes
    boot_sha256: str
    image_sha256: str
    release: str
    version_line: str


def _decompress(kernel: bytes) -> bytes:
    if kernel[:2] == b"\x1f\x8b":
        return gzip.decompress(kernel)
    if kernel[:4] == b"\x28\xb5\x2f\xfd":
        raise BootImageError("zstd-compressed kernel is not supported yet")
    if kernel[:4] == b"\xfd7zX":
        return lzma.decompress(kernel)
    if kernel[:4] in (b"\x04\x22\x4d\x18", b"\x02\x21\x4c\x18"):
        if lz4 is None:
            raise BootImageError("lz4 module is required for this kernel")
        return lz4.frame.decompress(kernel)
    return kernel


def extract_kernel(boot_path: str | Path) -> KernelImage:
    data = Path(boot_path).read_bytes()
    if len(data) < 4096 or data[:8] != b"ANDROID!":
        raise BootImageError("not an Android boot image")

    header_version = struct.unpack_from("<I", data, 40)[0]
    kernel_size = struct.unpack_from("<I", data, 8)[0]
    if header_version >= 3:
        kernel_offset = 4096
    else:
        page_size = struct.unpack_from("<I", data, 36)[0] or 2048
        kernel_offset = page_size

    if kernel_size <= 0 or kernel_offset + kernel_size > len(data):
        raise BootImageError("invalid kernel size/offset")

    kernel = _decompress(data[kernel_offset : kernel_offset + kernel_size])
    if len(kernel) < 0x40 or kernel[0x38:0x3c] != b"ARM\x64":
        raise BootImageError("kernel is not a raw arm64 Image (ARM\\x64 missing)")

    marker = b"Linux version "
    pos = kernel.find(marker)
    if pos < 0:
        raise BootImageError("Linux version string not found")
    end = kernel.find(b"\x00", pos)
    version_line = kernel[pos:end].decode("utf-8", "replace")
    m = re.search(r"Linux version (\S+)", version_line)
    if not m:
        raise BootImageError("could not parse kernel release")
    release = m.group(1)

    return KernelImage(
        raw=kernel,
        boot_sha256=hashlib.sha256(data).hexdigest().upper(),
        image_sha256=hashlib.sha256(kernel).hexdigest().upper(),
        release=release,
        version_line=version_line,
    )
