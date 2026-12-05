"""Compare a derived profile against a known baseline."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class CompareError(RuntimeError):
    pass


def _num(value: Any) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        return int(value, 0)
    raise CompareError(f"not a number: {value!r}")


def compare(profile: dict[str, Any], baseline: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for key in ("engine", "kernel"):
        if key in baseline and profile.get(key) != baseline[key]:
            errors.append(f"{key}: derived={profile.get(key)!r} baseline={baseline[key]!r}")

    expected = baseline.get("profile", {})
    actual = profile.get("profile", {})
    for key, want in expected.items():
        if key not in actual:
            errors.append(f"{key}: missing in derived profile")
            continue
        if _num(actual[key]) != _num(want):
            errors.append(
                f"{key}: derived={_num(actual[key]):#x} baseline={_num(want):#x}"
            )
    return errors


def load(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text())
