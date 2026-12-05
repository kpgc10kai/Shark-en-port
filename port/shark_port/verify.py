"""Verify Shark-en clean-boot logs on the PC."""
from __future__ import annotations

import re
from pathlib import Path


class VerifyError(RuntimeError):
    pass


UID_KSU = re.compile(r"uid=0\(root\).*context=u:r:ksu:s0")


def check_log(text: str) -> dict:
    checks = {
        "result_success": "RESULT=SUCCESS" in text,
        "exit_zero": "exploit exit=0" in text,
        "uid_ksu": bool(UID_KSU.search(text)),
        "enforcing": re.search(r"(?m)^(?:\d{2}:\d{2}:\d{2}\s+)?Enforcing\s*$", text) is not None,
        "module_loaded": "KernelSU module loaded" in text,
    }
    return {
        "ok": all(checks.values()),
        "checks": checks,
        "failed": [name for name, ok in checks.items() if not ok],
    }


def verify_logs(paths: list[str]) -> dict:
    results = []
    for raw in paths:
        path = Path(raw)
        if not path.exists():
            raise VerifyError(f"log not found: {path}")
        result = check_log(path.read_text(encoding="utf-8", errors="replace"))
        results.append({"path": str(path), **result})
    valid = sum(1 for result in results if result["ok"])
    return {
        "valid": valid,
        "total": len(results),
        "three_of_three": valid == 3 and len(results) == 3,
        "results": results,
    }
