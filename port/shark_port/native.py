"""Generate native profile table entries for runtime-table engines."""
from __future__ import annotations

import re
import shutil
from pathlib import Path

TABLES = {
    "k61269": ("exploit/src/K61269_plant.c", "k61269_profile", "k61269_profiles"),
    "k61258": ("exploit/src/K61258_plant.c", "k61258_profile", "k61258_profiles"),
    "k66118": ("exploit/src/K66118_plant.c", "k66118_profile", "k66118_profiles"),
    "k61821": ("exploit/src/K61821_plant.c", "kernel_build", "kernel_builds"),
}
FIELDS = (
    "timer_site",
    "timer_low21",
    "copy_low21",
    "selinux_state",
    "panic_on_warn",
    "root_user",
    "init_user_ns",
    "init_ucounts",
    "init_groups",
)


class NativePatchError(RuntimeError):
    pass


def _num(value) -> int:
    if isinstance(value, bool):
        raise NativePatchError("boolean profile value")
    if isinstance(value, int):
        return value
    return int(str(value), 0)


def _entry(profile: dict) -> str:
    engine = profile.get("engine")
    fields = profile.get("profile", {})
    kernel = profile["kernel"]
    if engine == "k61821":
        keys = ("timer_link", "rb_alloc_link", "selinux_link", "user_ns_link",
                "root_user_link", "groups_link", "ucounts_link", "task_link")
        missing = [key for key in keys + ("task_bytes",) if key not in fields]
        if missing:
            raise NativePatchError(f"missing profile fields: {', '.join(missing)}")
        vals = [_num(fields[key]) for key in keys]
        return (
            "    {\n"
            "        /* Added by shark-port. Review before release. */\n"
            f"        \"{kernel}\",\n"
            f"        UINT64_C({vals[0]:#x}),\n"
            f"        UINT64_C({vals[1]:#x}),\n"
            f"        UINT64_C({vals[2]:#x}),\n"
            f"        UINT64_C({vals[3]:#x}),\n"
            f"        UINT64_C({vals[4]:#x}),\n"
            f"        UINT64_C({vals[5]:#x}),\n"
            f"        UINT64_C({vals[6]:#x}),\n"
            f"        UINT64_C({vals[7]:#x}),\n"
            f"        {_num(fields['task_bytes'])},\n"
            "    },\n"
        )

    missing = [key for key in FIELDS if key not in fields]
    if missing:
        raise NativePatchError(f"missing profile fields: {', '.join(missing)}")
    values = [_num(fields[key]) for key in FIELDS]
    if engine == "k66118":
        if "task_cred" not in fields:
            raise NativePatchError("missing profile field: task_cred")
        return (
            "    {\n"
            "        /* Added by shark-port. Review before release. */\n"
            f"        \"{kernel}\",\n"
            f"        {values[0]:#x}ULL, {values[1]:#x}ULL, {values[2]:#x}ULL,\n"
            f"        {values[3]:#x}ULL, {values[4]:#x}ULL,\n"
            f"        {values[5]:#x}ULL, {values[6]:#x}ULL,\n"
            f"        {values[7]:#x}ULL, {values[8]:#x}ULL,\n"
            "        K66118_FLAG_RELIABILITY,\n"
            f"        {_num(fields['task_cred']):#x}ULL,\n"
            "    },\n"
        )
    return (
        "    {\n"
        "        /* Added by shark-port. Review before release. */\n"
        f"        \"{kernel}\",\n"
        f"        {values[0]:#x}ULL, {values[1]:#x}ULL, {values[2]:#x}ULL,\n"
        f"        {values[3]:#x}ULL, {values[4]:#x}ULL,\n"
        f"        {values[5]:#x}ULL, {values[6]:#x}ULL,\n"
        f"        {values[7]:#x}ULL, {values[8]:#x}ULL,\n"
        "    },\n"
    )


def preview(profile: dict) -> str:
    return _entry(profile)


def add_native_profile(repo: str | Path, profile: dict, backup: bool = False) -> str:
    engine = profile.get("engine", "")
    if engine not in TABLES:
        raise NativePatchError(f"native auto-patch is not supported for {engine}")
    rel, struct, table = TABLES[engine]
    path = Path(repo) / rel
    if not path.exists():
        raise NativePatchError(f"engine source not found: {path}")
    text = path.read_text(encoding="utf-8")
    if profile["kernel"] in text:
        return "native profile already present"
    if backup:
        shutil.copy2(path, path.with_name(path.name + ".shark-port.bak"))
    marker = f"static const struct {struct} {table}[] = {{"
    start = text.find(marker)
    if start < 0:
        raise NativePatchError(f"profile table not found in {path}")
    match = re.search(r"(?m)^};", text[start:])
    if not match:
        raise NativePatchError(f"profile table end not found in {path}")
    end = start + match.start()
    text = text[:end] + _entry(profile) + text[end:]
    path.write_text(text, encoding="utf-8")
    return "native profile added"
