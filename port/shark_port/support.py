"""Owner support request generation."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from .diagnose import diagnose

REPO = "kpgc10kai/Shark-en-port"


class SupportError(RuntimeError):
    pass


def title(report: dict, model: str | None = None) -> str:
    who = model or report.get("device") or "unknown device"
    return f"[Port] {who} / {report.get('kernel', 'unknown kernel')}"


def render(report: dict, logs: list[str] | None = None, model: str | None = None, build: str | None = None, ota: str | None = None) -> str:
    lines = [
        "# Owner porting request",
        "",
        "## Summary",
        "",
        f"- model: {model or report.get('device') or '(not provided)'}",
        f"- build: {build or '(not provided)'}",
        f"- kernel: `{report.get('kernel')}`",
        f"- engine: `{report.get('engine')}`",
        f"- boot SHA-256: `{report.get('boot_sha256')}`",
        f"- image SHA-256: `{report.get('image_sha256')}`",
        f"- classification: `{report.get('classification')}`",
        f"- baseline: `{report.get('baseline')}`",
        "",
        "## Requested work",
        "",
        f"{report.get('recommended_action')}",
        "",
        "## Exact firmware / OTA",
        "",
        ota or "(attach or paste the exact full OTA / boot.img link here)",
        "",
        "## Next step from the tool",
        "",
        "```text",
        str(report.get("next")),
        "```",
        "",
    ]
    diffs = report.get("differences") or {}
    if diffs:
        lines += ["## Differences", "", "```text"]
        for key in sorted(diffs):
            item = diffs[key]
            lines.append(f"{key}: derived={item.get('derived')} baseline={item.get('baseline')}")
        lines += ["```", ""]
    if logs:
        diag = diagnose(logs)
        lines += [
            "## Log diagnosis",
            "",
            "```json",
            json.dumps(diag, indent=2),
            "```",
            "",
        ]
    lines += [
        "## Diagnostic report",
        "",
        "```json",
        json.dumps(report, indent=2),
        "```",
        "",
        "## Checklist",
        "",
        "- [ ] exact full OTA / boot.img is attached",
        "- [ ] the device can be rebooted for testing",
        "- [ ] logs are from clean boots (one One-click per boot)",
        "- [ ] I understand this is a request, not a support promise",
        "",
    ]
    return "\n".join(lines)


def open_issue(markdown_path: str | Path, issue_title: str) -> str:
    gh = "gh"
    try:
        proc = subprocess.run(
            [gh, "issue", "create", "--repo", REPO, "--title", issue_title, "--body-file", str(markdown_path)],
            capture_output=True, text=True, timeout=120,
        )
    except FileNotFoundError as exc:
        raise SupportError("gh CLI not found; open the issue form and paste the report") from exc
    if proc.returncode != 0:
        raise SupportError((proc.stderr or proc.stdout).strip() or "gh issue create failed")
    return proc.stdout.strip()
