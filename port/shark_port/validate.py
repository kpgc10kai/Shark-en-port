"""Structural validation for a generated profile JSON."""
from __future__ import annotations

from typing import Any


class ValidationError(RuntimeError):
    pass


ENGINES = {"k61157", "k61258", "k61269", "k66118", "k61821"}
COMMON = {
    "timer_site", "timer_low21", "copy_low21",
    "selinux_state", "panic_on_warn", "root_user",
    "init_user_ns", "init_ucounts", "init_groups",
    "task_cred", "cred_uid", "k_itimer_it",
}
K61821 = {
    "timer_link", "rb_alloc_link", "selinux_link", "user_ns_link",
    "root_user_link", "groups_link", "ucounts_link", "task_link",
    "task_bytes",
}


def _int(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return value >= 0
    if isinstance(value, str):
        try:
            return int(value, 0) >= 0
        except ValueError:
            return False
    return False


def validate(profile: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for key in ("schema", "generated_by", "engine", "kernel", "boot_sha256", "image_sha256", "profile", "sites"):
        if key not in profile:
            errors.append(f"missing top-level field: {key}")
    if errors:
        return errors

    if profile["schema"] != 1:
        errors.append("schema must be 1")
    if profile["engine"] not in ENGINES:
        errors.append(f"unknown engine: {profile['engine']!r}")
    for key in ("boot_sha256", "image_sha256"):
        value = profile.get(key)
        if not isinstance(value, str) or len(value) != 64:
            errors.append(f"{key} must be 64 hex characters")

    fields = profile.get("profile")
    if not isinstance(fields, dict):
        return errors + ["profile must be an object"]
    required = K61821 if profile["engine"] == "k61821" else COMMON
    for key in sorted(required):
        if key not in fields:
            errors.append(f"missing profile field: {key}")
        elif not _int(fields[key]):
            errors.append(f"profile field {key} must be a non-negative integer")

    sites = profile.get("sites")
    if not isinstance(sites, dict):
        errors.append("sites must be an object")
    else:
        for name in ("timer", "copy"):
            site = sites.get(name)
            if not isinstance(site, dict):
                errors.append(f"missing site: {name}")
                continue
            for key in ("function", "site", "target", "target_name"):
                if key not in site:
                    errors.append(f"site {name} missing {key}")
            for key in ("site", "target"):
                if key in site and not _int(site[key]):
                    errors.append(f"site {name}.{key} must be a non-negative integer")
    return errors
