"""Extract a boot partition from an Android OTA payload.bin."""
from __future__ import annotations

import json
import struct
import zipfile
from pathlib import Path
from typing import BinaryIO

BLOCK = 4096


class PayloadError(RuntimeError):
    pass


def _read_exact(f: BinaryIO, n: int) -> bytes:
    data = f.read(n)
    if len(data) != n:
        raise PayloadError("unexpected end of payload")
    return data


def _extract_boot(f: BinaryIO) -> bytes:
    header = f.read(20)
    if len(header) != 20 or header[:4] != b"CrAU":
        raise PayloadError("not an Android payload (CrAU missing)")
    version = struct.unpack_from(">Q", header, 4)[0]
    manifest_size = struct.unpack_from(">Q", header, 12)[0]
    metadata_sig_size = 0
    if version >= 2:
        metadata_sig_size = struct.unpack(">I", _read_exact(f, 4))[0]
    raw_manifest = _read_exact(f, manifest_size)
    try:
        manifest = json.loads(raw_manifest)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise PayloadError(f"payload manifest is not JSON: {exc}") from exc
    data_start = f.tell() + metadata_sig_size

    for part in manifest.get("partitions", []):
        if part.get("partition_name") != "boot":
            continue
        info = part.get("new_partition_info") or {}
        size = int(info.get("size") or 0)
        if not size:
            size = max(
                (
                    (int(ext.get("start_block", 0)) + int(ext.get("num_blocks", 0)))
                    * BLOCK
                    for op in part.get("operations", [])
                    for ext in op.get("dst_extents", [])
                ),
                default=0,
            )
        out = bytearray(size)
        for op in part.get("operations", []):
            op_type = op.get("type")
            for ext in op.get("dst_extents", []):
                start = int(ext.get("start_block", 0)) * BLOCK
                count = int(ext.get("num_blocks", 0)) * BLOCK
                if start >= size:
                    continue
                count = min(count, size - start)
                if op_type == "ZERO":
                    out[start : start + count] = b"\x00" * count
                elif op_type == "REPLACE":
                    blob = op.get("data")
                    if not blob:
                        raise PayloadError("REPLACE operation without data")
                    f.seek(data_start + int(blob.get("offset", 0)))
                    chunk = _read_exact(f, int(blob.get("size", 0)))
                    out[start : start + len(chunk)] = chunk[:count]
                elif op_type == "DISCARD":
                    out[start : start + count] = b"\x00" * count
                else:
                    raise PayloadError(f"unsupported operation: {op_type}")
        return bytes(out)
    raise PayloadError("boot partition not found in payload")


def extract_boot_from_payload(path: str | Path) -> bytes:
    with Path(path).open("rb") as f:
        return _extract_boot(f)


def _read_payload(data: bytes) -> bytes:
    """Bytes wrapper used by tests."""
    import io

    return _extract_boot(io.BytesIO(data))


def extract_boot_from_ota(path: str | Path) -> bytes:
    path = Path(path)
    with zipfile.ZipFile(path) as zf:
        names = set(zf.namelist())
        if "boot.img" in names:
            return zf.read("boot.img")
        if "payload.bin" not in names:
            raise PayloadError("OTA has neither boot.img nor payload.bin")
        with zf.open("payload.bin") as src:
            import tempfile

            with tempfile.NamedTemporaryFile(prefix="shark-payload-", suffix=".bin") as tmp:
                while True:
                    chunk = src.read(8 * 1024 * 1024)
                    if not chunk:
                        break
                    tmp.write(chunk)
                tmp.flush()
                return extract_boot_from_payload(tmp.name)
