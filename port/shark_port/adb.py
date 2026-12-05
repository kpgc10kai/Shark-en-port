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


def _run_bytes(args: list[str], timeout: int = 120) -> bytes:
    proc = subprocess.run(args, capture_output=True, timeout=timeout)
    if proc.returncode != 0:
        raise AdbError(proc.stderr.decode(errors="replace").strip() or f"adb failed: {args}")
    return proc.stdout


def _pull_debug_history(package: str, target: Path, serial: str | None) -> int:
    try:
        listing = _run(_base(serial) + ["shell", "run-as", package, "ls", "files/history"])
    except AdbError:
        return 0
    count = 0
    for name in listing.splitlines():
        name = name.strip()
        if not name.endswith((".log", ".txt")):
            continue
        data = _run_bytes(_base(serial) + ["exec-out", "run-as", package, "cat", f"files/history/{name}"])
        dest = target / "history"
        dest.mkdir(parents=True, exist_ok=True)
        (dest / name).write_bytes(data)
        count += 1
    return count


def reboot_reason(serial: str | None = None) -> dict:
    reason = _run(_base(serial) + ["shell", "getprop", "ro.boot.bootreason"])
    history = _run(_base(serial) + ["shell", "getprop", "persist.sys.boot.reason.history"])
    return {"reason": reason, "history": history}


def pull_logs(
    package: str = "com.shark.kty.port",
    out: str | Path = "logs",
    serial: str | None = None,
) -> str:
    remote = f"/sdcard/Android/data/{package}/files/"
    target = Path(out)
    target.mkdir(parents=True, exist_ok=True)
    external = _run(_base(serial) + ["pull", remote, str(target.resolve())], timeout=600)
    if not list(target.rglob("*.txt")) and not list(target.rglob("*.log")):
        count = _pull_debug_history(package, target, serial)
        if count:
            return f"{external}\npulled {count} debug history log(s)"
    return external
