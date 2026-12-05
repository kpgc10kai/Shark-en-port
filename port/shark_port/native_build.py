"""Build the Rust/C native runners and install them into jniLibs."""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
from pathlib import Path


class NativeBuildError(RuntimeError):
    pass


def find_ndk() -> str:
    env = os.environ.get("ANDROID_NDK_HOME") or os.environ.get("ANDROID_NDK_ROOT")
    if env:
        return env
    sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
    if sdk:
        ndk = Path(sdk) / "ndk"
        if ndk.is_dir():
            candidates = sorted((p for p in ndk.iterdir() if p.is_dir()), reverse=True)
            if candidates:
                return str(candidates[0])
    raise NativeBuildError("Android NDK not found; set ANDROID_NDK_HOME")


def build_all(repo: str | Path, ndk: str | None = None) -> dict:
    root = Path(repo)
    script = root / "exploit" / "build-all.sh"
    if not script.exists():
        raise NativeBuildError(f"build-all.sh not found: {script}")
    if not shutil.which("cargo"):
        raise NativeBuildError("cargo not found")
    ndk_path = str(Path(ndk).resolve()) if ndk else find_ndk()

    env = dict(os.environ)
    env["ANDROID_NDK_HOME"] = ndk_path
    if os.name == "nt":
        bash = Path(os.environ.get("ProgramFiles", "")) / "Git/bin/bash.exe"
        if not bash.exists():
            bash = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Git/bin/bash.exe"
        if not bash.exists():
            bash = Path(shutil.which("bash") or "")
        if not bash.exists():
            raise NativeBuildError("Git Bash not found")
        unix_root = "/" + root.drive[0].lower() + root.as_posix()[2:]
        cmd = [str(bash), "-lc", f"cd '{unix_root}' && ./exploit/build-all.sh"]
    else:
        cmd = ["sh", str(script)]

    proc = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True, timeout=1800)
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout)[-4000:]
        raise NativeBuildError(tail)

    out = root / "app" / "app" / "src" / "main" / "jniLibs" / "arm64-v8a"
    libs = {}
    for path in sorted(out.glob("lib*.so")):
        libs[path.name] = hashlib.sha256(path.read_bytes()).hexdigest().upper()
    if not libs:
        raise NativeBuildError(f"no libs produced under {out}")
    return {"ndk": ndk_path, "libs": libs}
