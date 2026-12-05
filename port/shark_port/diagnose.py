"""Classify port test failures without changing a profile."""
from __future__ import annotations

import re
from pathlib import Path

from .verify import check_log

STAGE_FIELDS = {
    "fake-cred": ["task_cred", "cred_uid", "copy_low21", "timer_site", "BTF layout"],
    "fake_uid": ["cred_uid", "cred offsets"],
    "fake_euid": ["cred_uid", "cred offsets"],
    "selinux": ["selinux_state", "panic_on_warn", "root_user"],
    "late-load": ["manager / ksud / LKM (not a profile field)"],
    "module": ["manager / ksud / LKM (not a profile field)"],
}
STAGE_RE = re.compile(r"(?:stage\s+([a-zA-Z0-9_-]+)\s+failed|FAIL=([a-zA-Z0-9_-]+))")
EXIT_RE = re.compile(r"(?:EXIT=|exploit exit=)(\d+)")


def classify_reboot_reason(reason: str) -> str:
    value = reason.lower()
    if "opex_incremental" in value:
        return "oplus-ota"
    if "shell" in value:
        return "root-shell"
    if "watchdog" in value or "panic" in value:
        return "kernel"
    if "thermal" in value:
        return "thermal"
    return "unknown"


def analyze_text(text: str) -> dict:
    stages = []
    for match in STAGE_RE.finditer(text):
        stage = match.group(1) or match.group(2)
        if stage and stage not in stages:
            stages.append(stage)
    exit_match = EXIT_RE.findall(text)
    return {
        "success": check_log(text)["ok"],
        "stages": stages,
        "exit": int(exit_match[-1]) if exit_match else None,
        "burst_missed": "burst missed" in text,
        "module_loaded": "KernelSU module loaded" in text,
        "ksu_context": "context=u:r:ksu:s0" in text,
    }


def diagnose(paths: list[str]) -> dict:
    runs = []
    for raw in paths:
        path = Path(raw)
        if not path.exists():
            raise FileNotFoundError(raw)
        result = analyze_text(path.read_text(encoding="utf-8", errors="replace"))
        runs.append({"path": str(path), **result})

    successes = [r for r in runs if r["success"]]
    failures = [r for r in runs if not r["success"]]
    stages = sorted({s for r in failures for s in r["stages"]})
    if successes and failures:
        if any(r["burst_missed"] for r in failures):
            classification = "runtime-unstable"
            action = "reboot and retry; do not edit the profile"
        else:
            classification = "intermittent"
            action = "gather more clean-boot runs before changing the profile"
    elif failures and len(stages) == 1:
        classification = "profile-suspect"
        action = f"review fields for stage {stages[0]}"
    elif failures and len(stages) > 1:
        classification = "boot-or-layout-suspect"
        action = "verify the exact boot/firmware and BTF layout"
    elif successes:
        classification = "success"
        action = "none"
    else:
        classification = "no-data"
        action = "provide logs"

    fields = sorted({f for stage in stages for f in STAGE_FIELDS.get(stage, [])})
    return {
        "runs": len(runs),
        "successes": len(successes),
        "failures": len(failures),
        "stages": stages,
        "classification": classification,
        "fields": fields,
        "action": action,
    }
