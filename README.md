<h1 align="center"><img src="docs/images/app-icon-watercolor.png" width="72" height="72" align="absmiddle" alt="Shark-en-port"> Shark-en-port</h1>

<p align="center"><b>Self-service porting toolkit and port builds for Shark-en</b></p>

> [!WARNING]
> **Early development. Not an official Shark-en build.**
> Profiles generated here are unverified. A wrong profile can panic, bootloop,
> or leave the device unusable. Use at your own risk and keep a full OTA /
> recovery path.

## What this is

`Shark-en-port` is the porting workspace for [Shark-en](https://github.com/kpgc10kai/Shark-en).
It exists so users can derive and test a profile for a device that is not in the
official supported list, without adding that device to Shark-en itself.

The official Shark-en app remains the stable, curated build. This repository is
for:

- deriving BTF offsets, call sites and data symbols from a boot image
- validating that a kernel is portable at all
- producing a `profile.json`
- building a separate `com.shark.kty.port` APK for self-testing
- optionally submitting a profile + 3/3 logs as a PR

It does **not** provide official support, a release key, or a promise that a
generated profile will work.

## Status

Phase 1 is complete: all five PC-side adapters (`k61157`, `k61258`, `k61269`,
`k66118`, `k61821`) are implemented and compared against known boot images.
Phase 2 is the app-side import path.

The V2562 / CVE-2026-99491 chain from Shark-en PR #133 is imported as a sixth
port target; see `docs/v2562-99491-import.md`. It is host-build verified, not
on-device verified.

```text
Phase 1  PC CLI: boot.img -> profile.json + validation report
Phase 2  app: import profile.json into a generic runner
Phase 3  app: derive a profile from boot.img on-device
Phase 4  app: process OTA / payload.bin on-device
```

Do not treat the current tree as ready for general use.

## Quick start (PC)

Requirements:

- Python 3.10+
- an exact `boot.img` for the device
- `capstone` and `lz4` Python packages

```bash
cd port
python -m pip install -e .
shark-port inspect /path/to/boot.img
shark-port derive /path/to/boot.img -o profile.json --device "My device"
```

`inspect` prints the exact kernel release, engine and SHA-256 values.
`derive` writes the generated profile and the allocator call sites. It refuses
kernels that have no known engine or whose BTF/symbols/sites cannot be resolved.

A profile is only a candidate. Test it with three separate clean boots, one
One-click per boot, and keep every log.

## Safety

- Use a device you own.
- Keep the stock `boot.img`, full OTA, and a recovery path.
- Do not flash partitions as part of profile derivation.
- A failed profile can reboot or hang the device. That is a failed run, not a
  stable result.
- Do not submit a profile as stable without 3/3 clean-boot evidence.

## Relationship to Shark-en

- [Shark-en](https://github.com/kpgc10kai/Shark-en) — official stable app and
  curated device profiles
- [Shark-en-port](https://github.com/kpgc10kai/Shark-en-port) — this porting
  workspace and self-built port APKs

The two use different application IDs and signing keys. A port APK cannot
update, or be updated by, the official Shark-en app.

## License

GPL-3.0. See [LICENSE](LICENSE).
