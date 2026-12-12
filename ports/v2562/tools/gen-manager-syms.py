#!/usr/bin/env python3
"""Build the vivo X300 Ultra manager symbol table.

`ko_patch` bakes every unresolved import of a manager LKM to an absolute
kernel address.  The stock table only covers KernelSU-Next's imports; the
other managers need a wider table.  This script regenerates the wide table
from the device's full kallsyms dump and the manager LKMs.

Usage:
    gen-manager-syms.py KSYMS OUT KO...

KSYMS is a `ksyms-fw.txt` dump: one "<hex-address> <name>" per line, recovered
from the matching kernel image.  KO is any number of manager LKMs; every
undefined symbol is collected.  `init_cred` is added because `ko_patch`'s
track_throne transform appends that import even when the LKM does not carry it.

The output is the `exploit/payload/v2562_syms_all.txt` format:
one "<name> <hex-address>" per line, sorted by name.
"""

import subprocess
import sys


def imports(path: str) -> set[str]:
    out = subprocess.run(
        ["readelf", "-sW", path], capture_output=True, text=True, check=True
    ).stdout
    names = set()
    for line in out.splitlines():
        fields = line.split()
        if len(fields) >= 8 and fields[6] == "UND":
            name = fields[7].split("@", 1)[0]
            if name:
                names.add(name)
    return names


def main() -> int:
    if len(sys.argv) < 4:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        print("usage: gen-manager-syms.py KSYMS OUT KO...", file=sys.stderr)
        return 2
    ksyms_path, out_path, *ko_paths = sys.argv[1:]

    kallsyms: dict[str, str] = {}
    with open(ksyms_path, encoding="utf-8") as f:
        for line in f:
            fields = line.split()
            if len(fields) == 2:
                kallsyms[fields[1]] = fields[0]

    wanted = {"init_cred"}
    for ko in ko_paths:
        wanted |= imports(ko)

    missing = sorted(name for name in wanted if name not in kallsyms)
    if missing:
        print("missing from the kallsyms dump:", file=sys.stderr)
        for name in missing:
            print(f"  {name}", file=sys.stderr)
        return 1

    with open(out_path, "w", encoding="utf-8") as f:
        for name in sorted(wanted):
            f.write(f"{name} {kallsyms[name]}\n")
    print(f"{len(wanted)} symbols -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
