"""Convert profile JSON numbers to a lossless string wire format.

Kotlin/org.json parses JSON integers as Long/Double; kernel addresses above
2^63 would lose precision. The app wire format stores every integer as a
lower-case hex string ("0x...").
"""
from __future__ import annotations

from typing import Any


def to_wire(value: Any) -> Any:
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return f"0x{value:x}"
    if isinstance(value, dict):
        return {key: item if key == "schema" else to_wire(item) for key, item in value.items()}
    if isinstance(value, list):
        return [to_wire(item) for item in value]
    return value
