"""Run the vendored BTF/kallsyms extractor and parse its output."""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path


class DeriveError(RuntimeError):
    pass


def _parse_values(path: Path) -> dict[str, int | None]:
    values: dict[str, int | None] = {}
    for line in path.read_text().splitlines():
        if "=" not in line:
            continue
        key, raw = line.split("=", 1)
        values[key] = None if raw == "MISSING" else int(raw, 16)
    return values


def _parse_symbols(path: Path) -> dict[str, list[int]]:
    symbols: dict[str, list[int]] = {}
    for line in path.read_text().splitlines():
        parts = line.split()
        if len(parts) != 3:
            continue
        addr, _kind, name = parts
        symbols.setdefault(name, []).append(int(addr, 16))
    return symbols


def derive(image: bytes) -> tuple[dict[str, int | None], dict[str, list[int]], str]:
    vendor = Path(__file__).resolve().parent.parent / "vendor" / "derive_offsets.py"
    if not vendor.exists():
        raise DeriveError(f"missing vendor extractor: {vendor}")

    with tempfile.TemporaryDirectory(prefix="shark-port-") as td:
        tmp = Path(td)
        (tmp / "Image").write_bytes(image)
        proc = subprocess.run(
            [sys.executable, str(vendor), "Image"],
            cwd=tmp,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if proc.returncode != 0:
            raise DeriveError(
                "BTF/kallsyms extraction failed:\n"
                + (proc.stderr or proc.stdout)[-4000:]
            )
        values_path = tmp / "static-values.txt"
        symbols_path = tmp / "kallsyms.txt"
        if not values_path.exists() or not symbols_path.exists():
            raise DeriveError("extractor did not produce static-values.txt/kallsyms.txt")
        return _parse_values(values_path), _parse_symbols(symbols_path), proc.stdout
