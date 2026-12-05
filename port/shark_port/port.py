"""Human-oriented, dry-run port analysis."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .bootimg import extract_kernel
from .compare import load
from .engines import build_profile
from .pipeline import classify, new_profile

HERE = Path(__file__).resolve().parent
DEFAULT_BASELINES = HERE.parent / "baselines"
NATIVE_AUTO = {"k61269", "k61258", "k66118", "k61821"}
MAPPING_FILE = Path("app/app/src/main/java/com/shark/kty/MainActivity.kt")
NATIVE_FILES = {
    "k61269": "exploit/src/K61269_plant.c",
    "k61258": "exploit/src/K61258_plant.c",
    "k66118": "exploit/src/K66118_plant.c",
    "k61821": "exploit/src/K61821_plant.c",
}


def _mapped(repo: str | None, kernel: str) -> bool:
    if not repo:
        return False
    path = Path(repo) / MAPPING_FILE
    return path.exists() and kernel in path.read_text(encoding="utf-8", errors="replace")


def _native_present(repo: str | None, engine: str, kernel: str) -> bool:
    if not repo or engine not in NATIVE_FILES:
        return False
    path = Path(repo) / NATIVE_FILES[engine]
    return path.exists() and kernel in path.read_text(encoding="utf-8", errors="replace")


class PortError(RuntimeError):
    pass


def _candidate_files(directory: Path, engine: str) -> list[Path]:
    out = []
    for path in sorted(directory.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if data.get("engine") == engine:
            out.append(path)
    return out


def choose_baseline(profile: dict[str, Any], directory: str | Path | None = None) -> Path:
    root = Path(directory) if directory else DEFAULT_BASELINES
    engine = profile.get("engine", "")
    files = _candidate_files(root, engine)
    if not files:
        raise PortError(f"no baseline for engine {engine} under {root}")

    exact_kernel = [p for p in files if json.loads(p.read_text(encoding="utf-8")).get("kernel") == profile.get("kernel")]
    if len(exact_kernel) == 1:
        return exact_kernel[0]
    exact_boot = [
        p for p in exact_kernel
        if json.loads(p.read_text(encoding="utf-8")).get("boot_sha256") == profile.get("boot_sha256")
    ]
    if len(exact_boot) == 1:
        return exact_boot[0]

    scored = []
    for path in files:
        result = classify(profile, load(path))
        scored.append((len(result["differences"]), path, result))
    scored.sort(key=lambda item: (item[0], item[1].name))
    best = scored[0][0]
    tied = [path for count, path, _ in scored if count == best]
    if len(tied) > 1:
        names = ", ".join(path.name for path in tied)
        raise PortError(f"multiple equally close baselines: {names}; pass --baseline")
    return scored[0][1]


def _fmt(value: Any) -> str:
    if value is None:
        return "(missing)"
    try:
        return f"{int(str(value), 0):#x}"
    except ValueError:
        return str(value)


def explain(report: dict[str, Any], baseline_path: Path | None) -> str:
    lines = [
        f"Kernel : {report['kernel']}",
        f"Engine : {report['engine']}",
        f"Input  : {report['boot_sha256']}",
        f"Baseline: {baseline_path if baseline_path else 'none (new profile)'}",
        "",
    ]
    diffs = report["differences"]
    if report.get("mapping_present"):
        lines.append("Mapping: already present")
    if report["classification"] == "new-profile":
        lines.append("Result : new profile (no baseline)")
        lines.append("Layout : unknown until a baseline or a device test is available")
        lines.append("Warning: use the exact firmware boot/OTA; same uname is not enough.")
    elif not diffs:
        lines.append("Result : exact match")
    else:
        lines.append(f"Result : {report['classification']}")
        layout = [k for k in diffs if k in {
            "task_cred", "task_real_cred", "cred_uid", "cred_gid",
            "cred_cap_inheritable", "cred_cap_permitted", "cred_cap_effective",
            "cred_cap_bset", "cred_cap_ambient", "cred_user", "cred_user_ns",
            "cred_ucounts", "cred_group_info", "cred_security", "k_itimer_it",
            "size_task_struct", "size_cred", "size_k_itimer", "task_bytes",
        }]
        lines.append(f"Layout : {'DIFFERENT' if layout else 'same'}")
        lines.append("")
        lines.append("Differences:")
        for key in sorted(diffs):
            item = diffs[key]
            lines.append(
                f"  {key}: derived={_fmt(item['derived'])} "
                f"baseline={_fmt(item['baseline'])}"
            )
    lines.append("")
    lines.append(f"Next   : {report['recommended_action']}")
    return "\n".join(lines)


def next_command(report: dict[str, Any], boot: str, baseline: Path, repo: str | None) -> str:
    kind = report["classification"]
    engine = report["engine"]
    repo_part = f" --repo {repo}" if repo else " --repo /path/to/Shark-en"
    base = f"shark-port pipeline {boot} --baseline {baseline}"
    if kind == "new-profile":
        if engine in NATIVE_AUTO:
            return f"shark-port pipeline {boot} --no-baseline{repo_part} --apply-native"
        if engine == "k61157":
            return f"shark-port k61157-snippet {boot} -o k61157-profile.h"
        return "manual review required; no supported native table for this engine"
    if kind == "exact":
        if _mapped(repo, report.get("kernel", "")):
            return f"{base}{repo_part} --build"
        return f"{base}{repo_part} --apply"
    if kind == "same-layout" and engine in NATIVE_AUTO:
        if _native_present(repo, engine, report.get("kernel", "")) and _mapped(repo, report.get("kernel", "")):
            return f"{base}{repo_part} --build"
        return f"{base}{repo_part} --apply-native"
    if kind == "same-layout" and engine == "k61157":
        return f"shark-port k61157-snippet {boot} -o k61157-profile.h"
    return "manual review required; the tool will not patch this profile"


def run(
    boot: str,
    device: str | None = None,
    baseline: str | None = None,
    baseline_dir: str | None = None,
    repo: str | None = None,
    no_baseline: bool = False,
) -> dict[str, Any]:
    kernel = extract_kernel(boot)
    profile = build_profile(kernel, str(Path(boot).resolve()))
    if device:
        profile["device"] = device
    if no_baseline:
        baseline_path = None
        result = new_profile(profile)
    else:
        if baseline:
            baseline_path = Path(baseline)
        else:
            baseline_path = choose_baseline(profile, baseline_dir)
        result = classify(profile, load(baseline_path))
    kernel_version = profile.get("kernel", "")
    mapped = _mapped(repo, kernel_version)
    native = _native_present(repo, profile.get("engine", ""), kernel_version)
    if result["classification"] == "exact" and mapped:
        result["recommended_action"] = "Mapping already present; build and verify."
    elif result["classification"] == "same-layout" and mapped and native:
        result["recommended_action"] = "Native profile and mapping already present; build and verify."
    report = {
        "kernel": kernel.release,
        "engine": profile.get("engine"),
        "device": device,
        "baseline": str(baseline_path) if baseline_path else None,
        "boot_sha256": kernel.boot_sha256,
        "image_sha256": kernel.image_sha256,
        "mapping_present": mapped,
        "native_present": native,
        "profile": profile,
        **result,
    }
    report["next"] = next_command(report, boot, baseline_path, repo)
    report["explanation"] = explain(report, baseline_path)
    return report
