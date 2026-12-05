"""Extract a boot partition from an Android OTA payload.bin."""
from __future__ import annotations

import json
import struct
import zipfile
from pathlib import Path
from typing import Any


class PayloadError(RuntimeError):
    pass


BLOCK = 4096


def _read_payload(data: bytes) -> bytes:
    if data[:4] != b"CrAU":
        raise PayloadError("not an Android payload (CrAU missing)")
    version = struct.unpack_from(">Q", data, 4)[0]
    manifest_size = struct.unpack_from(">Q", data, 12)[0]
    header = 20
    if version >= 2:
        metadata_sig_size = struct.unpack_from(">I", data, header)[0]
        header += 4
    else:
        metadata_sig_size = 0
    manifest_end = header + manifest_size
    if manifest_end > len(data):
        raise PayloadError("payload manifest exceeds file")
    try:
        manifest = json.loads(data[header:manifest_end])
    except json.JSONDecodeError as exc:
        raise PayloadError(f"payload manifest is not JSON: {exc}") from exc
    data_start = manifest_end + metadata_sig_size

    for part in manifest.get("partitions", []):
        if part.get("partition_name") != "boot":
            continue
        info = part.get("new_partition_info") or {}
        size = int(info.get("size") or 0)
        chunks: dict[int, bytes] = {}
        max_end = 0
        for op in part.get("operations", []):
            op_type = op.get("type")
            for ext in op.get("dst_extents", []):
                start = int(ext.get("start_block", 0)) * BLOCK
                count = int(ext.get("num_blocks", 0)) * BLOCK
                max_end = max(max_end, start + count)
                if op_type == "ZERO":
                    chunks[start] = b"\x00" * count
                elif op_type == "REPLACE":
                    blob = op.get("data")
                    if not blob:
                        raise PayloadError("REPLACE operation without data")
                    off = data_start + int(blob.get("offset", 0))
                    n = int(blob.get("size", 0))
                    if off + n > len(data):
                        raise PayloadError("payload data exceeds file")
                    chunks[start] = data[off : off + n]
                elif op_type in ("DISCARD",):
                    chunks[start] = b"\x00" * count
                else:
                    raise PayloadError(f"unsupported operation: {op_type}")
        if not size:
            size = max_end
        out = bytearray(size)
        for start, chunk in chunks.items():
            out[start : start + len(chunk)] = chunk[: max(0, size - start)]
        return bytes(out)
    raise PayloadError("boot partition not found in payload")


def extract_boot_from_ota(path: str | Path) -> bytes:
    path = Path(path)
    with zipfile.ZipFile(path) as zf:
        names = set(zf.namelist())
        if "boot.img" in names:
            return zf.read("boot.img")
        if "payload.bin" not in names:
            raise PayloadError("OTA has neither boot.img nor payload.bin")
        with zf.open("payload.bin") as src:
            # payload.bin can be many GB; stream it to a temporary file.
            import tempfile

            with tempfile.NamedTemporaryFile(prefix="shark-payload-", suffix=".bin") as tmp:
                while True:
                    chunk = src.read(8 * 1024 * 1024)
                    if not chunk:
                        break
                    tmp.write(chunk)
                tmp.flush()
                return _read_payload(Path(tmp.name).read_bytes())
