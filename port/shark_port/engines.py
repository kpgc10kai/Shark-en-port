"""Engine selection and profile JSON generation."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .bootimg import KernelImage
from .derive import DeriveError, derive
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


def build_profile(kernel: KernelImage, source: str) -> dict[str, Any]:
    engine = select_engine(kernel.release)
    btf, symbols, extractor_log = derive(kernel.raw)

    timer = find_alloc_site(kernel.raw, symbols, engine.timer_symbol)
    if timer is None:
        raise ProfileError(f"no allocator call site in {engine.timer_symbol}")
    copy = find_copy_site(kernel.raw, symbols)
    if copy is None:
        raise ProfileError("no allocator call site in copy_process/dup_task_struct")

    data = {name: _sym(symbols, name) for name in SYMBOLS}
    btf_profile = {
        "task_cred": _one(btf, "task_struct.cred"),
        "task_real_cred": _one(btf, "task_struct.real_cred"),
        "cred_uid": _one(btf, "cred.uid"),
        "cred_gid": _one(btf, "cred.gid"),
        "cred_cap_inheritable": _one(btf, "cred.cap_inheritable"),
        "cred_cap_permitted": _one(btf, "cred.cap_permitted"),
        "cred_cap_effective": _one(btf, "cred.cap_effective"),
        "cred_cap_bset": _one(btf, "cred.cap_bset"),
        "cred_cap_ambient": _one(btf, "cred.cap_ambient"),
        "cred_user": _one(btf, "cred.user"),
        "cred_user_ns": _one(btf, "cred.user_ns"),
        "cred_ucounts": _one(btf, "cred.ucounts"),
        "cred_group_info": _one(btf, "cred.group_info"),
        "cred_security": _one(btf, "cred.security"),
        "k_itimer_it": _one(btf, "k_itimer.it"),
        "size_task_struct": _one(btf, "size.task_struct"),
        "size_cred": _one(btf, "size.cred"),
        "size_k_itimer": _one(btf, "size.k_itimer"),
    }

    profile = {
        "timer_site": timer.site,
        "timer_low21": timer.site & 0x1FFFFF,
        "copy_low21": copy.site & 0x1FFFFF,
        "copy_site": copy.site,
        **data,
        **btf_profile,
    }

    return {
        "schema": 1,
        "generated_by": "shark-port",
        "source": source,
        "engine": engine.name,
        "kernel": kernel.release,
        "kernel_version_line": kernel.version_line,
        "boot_sha256": kernel.boot_sha256,
        "image_sha256": kernel.image_sha256,
        "profile": profile,
        "sites": {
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
        },
        "extractor": {"log_tail": extractor_log.splitlines()[-6:]},
    }


__all__ = ["ENGINES", "ProfileError", "build_profile", "select_engine", "DeriveError"]
