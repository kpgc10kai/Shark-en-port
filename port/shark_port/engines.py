"""Engine selection and profile JSON generation."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .bootimg import KernelImage
from .derive import DeriveError, derive, derive_symbols
from .disasm import find_alloc_site, find_copy_site


class ProfileError(RuntimeError):
    pass


@dataclass(frozen=True)
class Engine:
    name: str
    timer_symbol: str
    required_btf: tuple[str, ...]


ENGINES: tuple[Engine, ...] = (
    Engine("k61157", "do_timer_create", ("task_struct.cred", "cred.uid", "k_itimer.it")),
    Engine("k61258", "do_timer_create", ("task_struct.cred", "cred.uid", "k_itimer.it")),
    Engine("k61269", "do_timer_create", ("task_struct.cred", "cred.uid", "k_itimer.it")),
    Engine("k66118", "do_timer_create", ("task_struct.cred", "cred.uid", "k_itimer.it")),
    Engine("k61821", "do_timer_create", ("task_struct.cred", "cred.uid", "k_itimer.it")),
)

SYMBOLS = (
    "selinux_state",
    "panic_on_warn",
    "root_user",
    "init_user_ns",
    "init_ucounts",
    "init_groups",
)

# K61821 builds are stripped of embedded BTF. The task allocation size is a
# build config value; the known OnePlus 16 / Xiaomi 18 builds use 5248/5760.
K61821_DEFAULT_TASK_BYTES = 5248


def select_engine(release: str) -> Engine:
    if release.startswith("6.1.157"):
        return ENGINES[0]
    if release.startswith("6.12.58"):
        return ENGINES[1]
    if release.startswith("6.12."):
        return ENGINES[2]
    if release.startswith("6.6."):
        return ENGINES[3]
    if release.startswith("6.18."):
        return ENGINES[4]
    raise ProfileError(f"no porting engine for kernel {release}")


def _one(values: dict[str, int | None], key: str) -> int:
    value = values.get(key)
    if value is None:
        raise ProfileError(f"missing BTF field: {key}")
    return value


def _sym(symbols: dict[str, list[int]], name: str) -> int:
    addrs = symbols.get(name, [])
    if len(addrs) != 1:
        raise ProfileError(f"expected exactly one {name}, got {len(addrs)}")
    return addrs[0]


def _btf_values(values: dict[str, int | None]) -> dict[str, int]:
    return {
        "task_cred": _one(values, "task_struct.cred"),
        "task_real_cred": _one(values, "task_struct.real_cred"),
        "cred_uid": _one(values, "cred.uid"),
        "cred_gid": _one(values, "cred.gid"),
        "cred_cap_inheritable": _one(values, "cred.cap_inheritable"),
        "cred_cap_permitted": _one(values, "cred.cap_permitted"),
        "cred_cap_effective": _one(values, "cred.cap_effective"),
        "cred_cap_bset": _one(values, "cred.cap_bset"),
        "cred_cap_ambient": _one(values, "cred.cap_ambient"),
        "cred_user": _one(values, "cred.user"),
        "cred_user_ns": _one(values, "cred.user_ns"),
        "cred_ucounts": _one(values, "cred.ucounts"),
        "cred_group_info": _one(values, "cred.group_info"),
        "cred_security": _one(values, "cred.security"),
        "k_itimer_it": _one(values, "k_itimer.it"),
        "size_task_struct": _one(values, "size.task_struct"),
        "size_cred": _one(values, "size.cred"),
        "size_k_itimer": _one(values, "size.k_itimer"),
    }


def _sites(kernel: KernelImage, symbols: dict[str, list[int]], timer_symbol: str):
    timer = find_alloc_site(kernel.raw, symbols, timer_symbol)
    if timer is None:
        raise ProfileError(f"no allocator call site in {timer_symbol}")
    copy = find_copy_site(kernel.raw, symbols)
    if copy is None:
        raise ProfileError("no allocator call site in copy_process/dup_task_struct")
    return timer, copy


def _build_btf_profile(kernel: KernelImage, engine: Engine) -> dict[str, Any]:
    btf, symbols, extractor_log = derive(kernel.raw)
    timer, copy = _sites(kernel, symbols, engine.timer_symbol)
    data = {name: _sym(symbols, name) for name in SYMBOLS}
    profile = {
        "timer_site": timer.site,
        "timer_low21": timer.site & 0x1FFFFF,
        "copy_low21": copy.site & 0x1FFFFF,
        "copy_site": copy.site,
        **data,
        **_btf_values(btf),
    }
    return {
        "schema": 1,
        "generated_by": "shark-port",
        "engine": engine.name,
        "kernel": kernel.release,
        "kernel_version_line": kernel.version_line,
        "boot_sha256": kernel.boot_sha256,
        "image_sha256": kernel.image_sha256,
        "profile": profile,
        "sites": _site_dict(timer, copy),
        "extractor": {"log_tail": extractor_log.splitlines()[-6:]},
    }


def _site_dict(timer, copy) -> dict[str, Any]:
    return {
        "timer": {
            "function": timer.function,
            "caller": timer.caller,
            "site": timer.site,
            "target": timer.target,
            "target_name": timer.target_name,
        },
        "copy": {
            "function": copy.function,
            "caller": copy.caller,
            "site": copy.site,
            "target": copy.target,
            "target_name": copy.target_name,
        },
    }


def _build_k61821_profile(kernel: KernelImage, engine: Engine) -> dict[str, Any]:
    symbols, extractor_log = derive_symbols(kernel.raw)
    timer, copy = _sites(kernel, symbols, engine.timer_symbol)
    profile = {
        "timer_link": timer.site,
        "rb_alloc_link": _sym(symbols, "rb_alloc"),
        "selinux_link": _sym(symbols, "selinux_state"),
        "user_ns_link": _sym(symbols, "init_user_ns"),
        "root_user_link": _sym(symbols, "root_user"),
        "groups_link": _sym(symbols, "init_groups"),
        "ucounts_link": _sym(symbols, "init_ucounts"),
        "task_link": copy.site,
        "task_bytes": K61821_DEFAULT_TASK_BYTES,
    }
    return {
        "schema": 1,
        "generated_by": "shark-port",
        "engine": engine.name,
        "kernel": kernel.release,
        "kernel_version_line": kernel.version_line,
        "boot_sha256": kernel.boot_sha256,
        "image_sha256": kernel.image_sha256,
        "profile": profile,
        "sites": _site_dict(timer, copy),
        "extractor": {"log_tail": extractor_log.splitlines()[-6:]},
        "notes": [
            "K61821 has no embedded BTF; task_bytes is the engine default "
            f"({K61821_DEFAULT_TASK_BYTES})."
        ],
    }


def build_profile(kernel: KernelImage, source: str) -> dict[str, Any]:
    engine = select_engine(kernel.release)
    if engine.name == "k61821":
        result = _build_k61821_profile(kernel, engine)
    else:
        result = _build_btf_profile(kernel, engine)
    result["source"] = source
    return result


__all__ = ["ENGINES", "ProfileError", "build_profile", "select_engine", "DeriveError"]
