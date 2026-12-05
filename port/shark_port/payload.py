"""Extract a boot partition from an Android OTA payload.bin."""
from __future__ import annotations

import bz2
import json
import lzma
import struct
import zipfile
from pathlib import Path
from typing import Any, BinaryIO

BLOCK = 4096


class PayloadError(RuntimeError):
    pass


def _varint(buf: bytes, pos: int) -> tuple[int, int]:
    value = 0
    shift = 0
    while pos < len(buf):
        byte = buf[pos]
        pos += 1
        value |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return value, pos
        shift += 7
        if shift > 63:
            break
    raise PayloadError("truncated protobuf varint")


def _fields(buf: bytes):
    pos = 0
    while pos < len(buf):
        key, pos = _varint(buf, pos)
        field, wire = key >> 3, key & 7
        if wire == 0:
            value, pos = _varint(buf, pos)
        elif wire == 1:
            if pos + 8 > len(buf):
                raise PayloadError("truncated fixed64")
            value = buf[pos : pos + 8]
            pos += 8
        elif wire == 2:
            size, pos = _varint(buf, pos)
            if pos + size > len(buf):
                raise PayloadError("truncated length-delimited field")
            value = buf[pos : pos + size]
            pos += size
        elif wire == 5:
            if pos + 4 > len(buf):
                raise PayloadError("truncated fixed32")
            value = buf[pos : pos + 4]
            pos += 4
        else:
            raise PayloadError(f"unsupported protobuf wire type {wire}")
        yield field, wire, value


def _extent(buf: bytes) -> dict[str, int]:
    start = 0
    count = 0
    for field, wire, value in _fields(buf):
        if wire != 0:
            continue
        if field == 1:
            start = value
        elif field == 2:
            count = value
    return {"start_block": start, "num_blocks": count}


def _operation(buf: bytes) -> dict[str, Any]:
    op: dict[str, Any] = {
        "type": 0,
        "data_offset": 0,
        "data_length": 0,
        "dst_extents": [],
    }
    for field, wire, value in _fields(buf):
        if field == 1 and wire == 0:
            op["type"] = value
        elif field == 2 and wire == 0:
            op["data_offset"] = value
        elif field == 3 and wire == 0:
            op["data_length"] = value
        elif field == 6 and wire == 2:
            op["dst_extents"].append(_extent(value))
    return op


def _partition(buf: bytes) -> dict[str, Any]:
    part: dict[str, Any] = {"partition_name": "", "operations": [], "new_partition_info": {"size": 0}}
    for field, wire, value in _fields(buf):
        if field == 1 and wire == 2:
            part["partition_name"] = value.decode("utf-8", "replace")
        elif field == 7 and wire == 2:
            info = {"size": 0}
            for f, w, v in _fields(value):
                if f == 1 and w == 0:
                    info["size"] = v
            part["new_partition_info"] = info
        elif field == 8 and wire == 2:
            part["operations"].append(_operation(value))
    return part


def _parse_proto_manifest(buf: bytes) -> dict[str, Any]:
    manifest: dict[str, Any] = {"block_size": BLOCK, "partitions": []}
    for field, wire, value in _fields(buf):
        if field == 3 and wire == 0:
            manifest["block_size"] = value
        elif field == 13 and wire == 2:
            manifest["partitions"].append(_partition(value))
    return manifest


def _parse_manifest(buf: bytes) -> dict[str, Any]:
    try:
        parsed = json.loads(buf)
        if isinstance(parsed, dict):
            return parsed
    except (json.JSONDecodeError, UnicodeDecodeError):
        pass
    return _parse_proto_manifest(buf)


def _now(data: bytes) -> bytes:
    """Decompress a REPLACE payload blob if needed."""
    if data[:2] == b"BZ":
        return bz2.decompress(data)
    if data[:6] == b"\xfd7zXZ\x00":
        return lzma.decompress(data)
    return data


def _extract_boot(f: BinaryIO) -> bytes:
    header = f.read(20)
    if len(header) != 20 or header[:4] != b"CrAU":
        raise PayloadError("not an Android payload (CrAU missing)")
    version = struct.unpack_from(">Q", header, 4)[0]
    manifest_size = struct.unpack_from(">Q", header, 12)[0]
    metadata_sig_size = 0
    if version >= 2:
        metadata_sig_size = struct.unpack(">I", f.read(4))[0]
    raw_manifest = f.read(manifest_size)
    manifest = _parse_manifest(raw_manifest)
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
            if isinstance(op_type, str):
                op_type = {"REPLACE": 0, "REPLACE_BZ": 1, "REPLACE_XZ": 8, "ZERO": 6, "DISCARD": 7}.get(op_type, -1)
            for ext in op.get("dst_extents", []):
                start = int(ext.get("start_block", 0)) * BLOCK
                count = int(ext.get("num_blocks", 0)) * BLOCK
                if start >= size:
                    continue
                count = min(count, size - start)
                if op_type in (6, 7):  # ZERO / DISCARD
                    out[start : start + count] = b"\x00" * count
                elif op_type in (0, 1, 8):  # REPLACE / BZ / XZ
                    offset = int(op.get("data_offset", 0))
                    length = int(op.get("data_length", 0))
                    if op.get("data") is not None:
                        offset = int(op["data"].get("offset", 0))
                        length = int(op["data"].get("size", 0))
                    f.seek(data_start + offset)
                    blob = f.read(length)
                    blob = _now(blob)
                    out[start : start + len(blob)] = blob[:count]
                else:
                    raise PayloadError(f"unsupported operation type: {op_type}")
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
