"""Build a port APK from a checkout."""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
from pathlib import Path


class BuildError(RuntimeError):
    pass


def build_apk(
    repo: str | Path,
    version_name: str,
    version_code: int,
    variant: str = "debug",
    keystore: str | None = None,
    store_password: str | None = None,
    key_alias: str | None = None,
    key_password: str | None = None,
) -> dict[str, str]:
    root = Path(repo)
    app = root / "app"
    bat = app / "gradlew.bat"
    gradlew = app / "gradlew"
    if not gradlew.exists() and not bat.exists():
        raise BuildError(f"gradlew not found under {app}")
    if variant not in ("debug", "release"):
        raise BuildError("variant must be debug or release")
    if variant == "release" and not keystore:
        raise BuildError("release build needs --keystore")
    if not (os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT") or (app / "local.properties").exists()):
        raise BuildError("set ANDROID_HOME/ANDROID_SDK_ROOT or create app/local.properties")

    env = dict(os.environ)
    env["SHARK_VERSION_NAME"] = version_name
    env["SHARK_VERSION_CODE"] = str(version_code)
    if keystore:
        env["SHARK_KEYSTORE"] = str(Path(keystore).resolve())
    if store_password:
        env["SHARK_STORE_PASSWORD"] = store_password
    if key_alias:
        env["SHARK_KEY_ALIAS"] = key_alias
    if key_password:
        env["SHARK_KEY_PASSWORD"] = key_password

    task = ":app:assembleDebug" if variant == "debug" else ":app:assembleRelease"
    if bat.exists():
        cmd = [str(bat), task, "--no-daemon"]
    elif os.name == "nt":
        candidates = [
            Path(os.environ.get("ProgramFiles", "")) / "Git/bin/bash.exe",
            Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Git/bin/bash.exe",
        ]
        bash = next((str(p) for p in candidates if p.exists()), None)
        if not bash:
            bash = shutil.which("bash")
        if not bash:
            raise BuildError("Windows needs Git Bash (bash.exe) to run ./gradlew")
        unix_app = "/" + app.drive[0].lower() + app.as_posix()[2:]
        cmd = [bash, "-lc", f"cd '{unix_app}' && ./gradlew {task} --no-daemon"]
    else:
        cmd = [str(gradlew), task, "--no-daemon"]
    proc = subprocess.run(cmd, cwd=app, env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise BuildError((proc.stderr or proc.stdout)[-4000:])

    out = app / "app" / "build" / "outputs" / "apk" / variant
    apks = sorted(out.glob("*.apk"))
    if not apks:
        raise BuildError(f"no APK produced under {out}")
    apk = apks[0]
    digest = hashlib.sha256(apk.read_bytes()).hexdigest().upper()
    return {
        "apk": str(apk),
        "sha256": digest,
        "version_name": version_name,
        "version_code": str(version_code),
        "variant": variant,
    }
