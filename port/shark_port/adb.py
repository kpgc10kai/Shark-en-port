"""Small ADB helpers for the PC-assisted 3/3 workflow."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path


class AdbError(RuntimeError):
    pass


def adb_path() -> str:
    env = os.environ.get("ADB")
    if env:
        return env
    sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
    if sdk:
        candidate = Path(sdk) / "platform-tools" / ("adb.exe" if os.name == "nt" else "adb")
        if candidate.exists():
            return str(candidate)
    found = shutil.which("adb")
    if found:
        return found
    raise AdbError("adb not found; set ADB or ANDROID_HOME/platform-tools")


def _run(args: list[str], timeout: int = 300) -> str:
    proc = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    if proc.returncode != 0:
        raise AdbError((proc.stderr or proc.stdout).strip() or f"adb failed: {args}")
    return proc.stdout.strip()


def _base(serial: str | None) -> list[str]:
    args = [adb_path()]
    if serial:
        args += ["-s", serial]
    return args


def install(apk: str | Path, serial: str | None = None) -> str:
    path = Path(apk)
    if not path.exists():
        raise AdbError(f"APK not found: {path}")
    return _run(_base(serial) + ["install", "-r", str(path.resolve())])


def launch(package: str = "com.shark.kty.port", serial: str | None = None) -> str:
    return _run(_base(serial) + ["shell", "monkey", "-p", package, "1"])


def pull_logs(
    package: str = "com.shark.kty.port",
    out: str | Path = "logs",
    serial: str | None = None,
) -> str:
    remote = f"/sdcard/Android/data/{package}/files/"
    target = Path(out)
    target.mkdir(parents=True, exist_ok=True)
    return _run(_base(serial) + ["pull", remote, str(target.resolve())], timeout=600)
