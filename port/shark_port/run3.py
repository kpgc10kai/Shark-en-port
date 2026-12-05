"""Interactive, PC-assisted 3/3 runner."""
from __future__ import annotations

import json
from pathlib import Path

from . import adb
from .verify import check_log


class RunError(RuntimeError):
    pass


def latest_log(directory: str | Path) -> Path:
    root = Path(directory)
    files = sorted(
        (p for p in root.rglob("*") if p.suffix in (".txt", ".log")),
        key=lambda p: p.stat().st_mtime, reverse=True,
    )
    if not files:
        raise RunError(f"no .txt log under {root}")
    return files[0]


def run_cycle(
    out: str | Path = "logs/3x",
    package: str = "com.shark.kty.port",
    serial: str | None = None,
    apk: str | None = None,
    input_fn=input,
) -> dict:
    root = Path(out)
    root.mkdir(parents=True, exist_ok=True)
    if apk:
        adb.install(apk, serial)
        adb.launch(package, serial)

    report = {"package": package, "serial": serial, "boots": [], "three_of_three": False}
    valid = 0
    attempt = 0
    while valid < 3:
        attempt += 1
        print(f"\n[{valid + 1}/3] clean boot #{attempt}")
        input_fn("端末を再起動し、起動完了後に Enter: ")
        input_fn("One-click を1回実行し、完了後に Enter: ")
        boot_dir = root / f"boot-{attempt}"
        try:
            adb.pull_logs(package, boot_dir, serial)
            log = latest_log(boot_dir)
            result = check_log(log.read_text(encoding="utf-8", errors="replace"))
        except (adb.AdbError, RunError) as exc:
            print(f"FAIL: {exc}")
            report["boots"].append({"attempt": attempt, "ok": False, "error": str(exc)})
            valid = 0
            continue
        entry = {"attempt": attempt, "log": str(log), "ok": result["ok"], "failed": result["failed"]}
        report["boots"].append(entry)
        if result["ok"]:
            valid += 1
            print(f"OK ({valid}/3)")
        else:
            valid = 0
            print("FAIL: " + ", ".join(result["failed"]))
            print("3回連続ではないため、最初からやり直します。")

    report["three_of_three"] = True
    report["valid_boots"] = valid
    path = root / "3x-report.json"
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"\n3/3 OK\nreport: {path}")
    return report
