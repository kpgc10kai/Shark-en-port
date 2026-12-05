# shark-port

PC-side profile derivation for [Shark-en-port](../README.md).

Full PC workflow: [docs/PC-WORKFLOW.md](docs/PC-WORKFLOW.md).

## Status

Phase 2-A. Derivation is verified for all five adapters: `k61157`, `k61258`,
`k61269`, `k66118` and `k61821`. The output is a candidate profile, not a
support promise.

## Requirements

- Python 3.10+
- `capstone` and `lz4` (`pip install -e .` installs both)
- an exact Android `boot.img` or OTA for the device

## Usage

```bash
cd port
python -m pip install -e .
shark-port inspect /path/to/boot.img
shark-port derive /path/to/boot.img -o profile.json --device "My device"
# app-importable, lossless addresses:
shark-port derive /path/to/boot.img -o profile-wire.json --wire
```

`inspect` prints the kernel release, engine name, boot/image SHA-256 and the
Linux version line. `derive` additionally writes:

```text
profile.json
  profile     BTF offsets, call sites, data symbols
  sites       timer / copy allocator call sites
  extractor   tail of the BTF/kallsyms log
```

The input may be an Android `boot.img`, a ZIP containing `boot.img`, or a full
OTA ZIP containing `payload.bin` with a `boot` partition.

Validate the JSON structure, or compare it with a known baseline:

```bash
shark-port validate profile.json
shark-port compare profile.json baselines/k61258-g925a.json
```


## Guided analysis

```bash
shark-port port boot.img --device "My device" --repo /path/to/Shark-en
```

This is the human-readable entry point. It selects a baseline, prints the
classification and field-level differences, and shows the next command. It
does not modify the repository.

## Port pipeline

```bash
shark-port pipeline boot.img \
  --baseline baselines/k61258-g925a.json \
  --device "My device" \
  --report report.json
```

The report classifies the candidate:

```text
exact             all compared fields match
same-layout       BTF layout matches, sites/data differ
different-layout  BTF layout differs; native work needed
```

For an `exact` profile, `--apply --repo /path/to/Shark-en` adds the
`PROFILE_BY_RELEASE` line. If the mapping already exists, `port` points at
`--build` instead.

For a `same-layout` profile, `--apply-native` appends the native table entry
and the mapping. Supported engines:

```text
k61269  k61258  k66118  k61821
```

`k61157` is a compile-time profile:

```bash
shark-port k61157-snippet boot.img -o k61157-profile.h
```

Review the generated `TODO` values before adding the block to
`experiments/ic-timer-lpe/core/profiles.h`.

Build and verify:

```bash
shark-port pipeline ... --repo /path/to/Shark-en-port --build
shark-port verify-cycle --apk app-debug.apk --out logs/3x
```

## Known baselines

`baselines/` contains constants recovered from known boot images. This is the
regression check for the derivation logic.

- `k61157-op12.json` - OnePlus 12 `g3d5d515`, OP12 engine
- `k61157-pjd110.json` - OnePlus 12 PJD110 `ge6e1b494`, same profile
- `k61258-g925a.json` - OPPO Find X9 `g925a103d`
- `k61269-g242.json` - OnePlus 15 `g242e1a07`
- `k61821-gf957.json` - OnePlus 16 `gf957accaf` (no BTF; symbols only)
- `k66118-gc4127.json` - OnePlus 13 `gc4127a25dcf`
- `k66118-gb1422.json` - OnePlus 13 PJZ110 `gb1422e39c313`

For `k61157-op12`, the engine uses `k_itimer=0x80` while BTF reports `0x78`;
that known engine-specific offset is recorded separately in the baseline and is
not treated as a derivation error.

## Engines

The adapters cover `k61157`, `k61258`, `k61269`, `k66118` and `k61821`. The
schema uses engine-specific fields; K61821 is symbol-only because its builds
omit embedded BTF.

## Limitations

- Compression support covers raw Image, gzip, xz and LZ4 (frame and legacy).
  Zstd is rejected.
- OTA extraction currently expects a `boot` partition inside `payload.bin`.
- A generated profile must still be tested on the device. The script cannot
  prove that the exploit will be stable.
- A wrong profile can panic or bootloop the device. Keep a full OTA and a
  recovery path.

## Tests

```bash
PYTHONPATH=. python -m unittest discover -s tests -v
```
