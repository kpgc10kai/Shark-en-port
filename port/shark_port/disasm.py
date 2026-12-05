"""AArch64 call-site discovery for allocator return addresses."""
from __future__ import annotations

from dataclasses import dataclass

from capstone import CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN, Cs


@dataclass
class CallSite:
    function: str
    caller: str
    site: int
    target: int
    target_name: str


def _alloc_targets(symbols: dict[str, list[int]]) -> dict[int, str]:
    out: dict[int, str] = {}
    for name, addrs in symbols.items():
        if name.startswith("kmem_cache_alloc"):
            for addr in addrs:
                out[addr] = name
    return out


def find_alloc_site(
    image: bytes,
    symbols: dict[str, list[int]],
    function: str,
    max_bytes: int = 0x800,
) -> CallSite | None:
    if "_text" not in symbols or function not in symbols:
        return None
    base = symbols["_text"][0]
    start = symbols[function][0]
    off = start - base
    if off < 0 or off >= len(image):
        return None
    code = image[off : min(len(image), off + max_bytes)]
    targets = _alloc_targets(symbols)
    if not targets:
        return None

    md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
    md.detail = True
    for insn in md.disasm(code, start):
        if insn.mnemonic != "bl" or not insn.operands:
            continue
        # Capstone's operand.imm is not reliable for this encoding; the
        # rendered operand is the absolute target.
        text = insn.op_str.strip()
        if not text.startswith("#0x"):
            continue
        target = int(text[1:], 16)
        if target in targets:
            return CallSite(
                function=function,
                caller=insn.address,
                site=insn.address + 4,
                target=target,
                target_name=targets[target],
            )
    return None


def find_copy_site(image: bytes, symbols: dict[str, list[int]]) -> CallSite | None:
    for function in ("copy_process", "dup_task_struct"):
        site = find_alloc_site(image, symbols, function)
        if site:
            return site
    return None
