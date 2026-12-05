"""PC-side port pipeline: inspect, derive, classify and optionally patch."""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from .bootimg import extract_kernel
from .compare import load
from .engines import build_profile

LAYOUT_COMMON = {
    "task_cred", "task_real_cred", "cred_uid", "cred_gid",
    "cred_cap_inheritable", "cred_cap_permitted", "cred_cap_effective",
    "cred_cap_bset", "cred_cap_ambient", "cred_user", "cred_user_ns",
    "cred_ucounts", "cred_group_info", "cred_security",
    "k_itimer_it", "size_task_struct", "size_cred", "size_k_itimer",
}
LAYOUT_K61821 = {"task_bytes"}
ENGINE_ENUM = {
    "k61157": "CVE61157",
    "k61258": "CVE61258",
    "k61269": "CVE61269",
    "k66118": "CVE66118",
    "k61821": "CVE61821",
}
MAPPING_FILE = Path("app/app/src/main/java/com/shark/kty/MainActivity.kt")


class PipelineError(RuntimeError):
    pass


def _num(value: Any) -> int:
    if isinstance(value, bool):
        raise ValueError("boolean is not a number")
    if isinstance(value, int):
        return value
    return int(str(value), 0)


def classify(profile: dict[str, Any], baseline: dict[str, Any]) -> dict[str, Any]:
    engine = profile.get("engine", "")
    actual = profile.get("profile", {})
    expected = baseline.get("profile", {})
    layout = LAYOUT_K61821 if engine == "k61821" else LAYOUT_COMMON

    differences: dict[str, dict[str, Any]] = {}
    for key, want in expected.items():
        if key not in actual:
            differences[key] = {"derived": None, "baseline": want, "reason": "missing"}
            continue
        if _num(actual[key]) != _num(want):
            differences[key] = {
                "derived": actual[key],
                "baseline": want,
                "reason": "different",
            }

    if not differences:
        kind = "exact"
        action = "Add a PROFILE_BY_RELEASE mapping; no native profile change needed."
    elif any(key in layout for key in differences):
        kind = "different-layout"
        action = "A new native profile or engine work is required; review the BTF/layout differences."
    else:
        kind = "same-layout"
        action = "BTF layout matches; add a native profile entry with the new sites/data, then map it."

    return {
        "classification": kind,
        "differences": differences,
        "recommended_action": action,
        "mapping": {
            "kernel": profile.get("kernel"),
            "enum": ENGINE_ENUM.get(engine, ""),
        },
    }


def new_profile(profile: dict[str, Any]) -> dict[str, Any]:
    engine = profile.get("engine", "")
    if engine == "k61157":
        action = "No baseline. Generate a K61157 snippet and review it."
    elif engine in {"k61269", "k61258", "k66118", "k61821"}:
        action = "No baseline. Add a native profile from the derived fields, then map it."
    else:
        action = "No baseline and no supported native table for this engine."
    return {
        "classification": "new-profile",
        "differences": {},
        "recommended_action": action,
        "mapping": {"kernel": profile.get("kernel"), "enum": ENGINE_ENUM.get(engine, "")},
    }


def mapping_line(kernel: str, engine: str) -> str:
    enum = ENGINE_ENUM.get(engine)
    if not enum:
        raise PipelineError(f"no app enum for {engine}")
    return f'            "{kernel}" to ExploitKind.{enum},'


def apply_mapping(repo: str | Path, profile: dict[str, Any], backup: bool = False) -> str:
    path = Path(repo) / MAPPING_FILE
    if not path.exists():
        raise PipelineError(f"mapping file not found: {path}")
    kernel = profile.get("kernel", "")
    line = mapping_line(kernel, profile.get("engine", ""))
    text = path.read_text(encoding="utf-8")
    if kernel in text:
        return "already mapped"
    if backup:
        shutil.copy2(path, path.with_name(path.name + ".shark-port.bak"))
    lines = text.splitlines()
    try:
        start = next(i for i, value in enumerate(lines) if "private val PROFILE_BY_RELEASE" in value)
    except StopIteration:
        raise PipelineError("PROFILE_BY_RELEASE block not found")
    close = next((i for i in range(start + 1, len(lines)) if lines[i].strip() == ")"), None)
    if close is None:
        raise PipelineError("PROFILE_BY_RELEASE closing parenthesis not found")
    lines.insert(close, line)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return "mapping added"


def run(
    boot: str,
    baseline: str | None = None,
    device: str | None = None,
    no_baseline: bool = False,
) -> dict[str, Any]:
    kernel = extract_kernel(boot)
    profile = build_profile(kernel, str(Path(boot).resolve()))
    if device:
        profile["device"] = device
    if no_baseline:
        result = new_profile(profile)
        baseline_path = None
    else:
        if not baseline:
            raise PipelineError("--baseline is required unless --no-baseline is used")
        baseline_path = Path(baseline)
        result = classify(profile, load(baseline_path))
    return {
        "kernel": kernel.release,
        "engine": profile.get("engine"),
        "device": device,
        "baseline": str(baseline_path.resolve()) if baseline_path else None,
        "boot_sha256": kernel.boot_sha256,
        "image_sha256": kernel.image_sha256,
        "profile": profile,
        **result,
    }


def write_report(report: dict[str, Any], path: str | Path | None) -> None:
    text = json.dumps(report, indent=2) + "\n"
    if path:
        Path(path).write_text(text, encoding="utf-8")
    else:
        print(text, end="")
