# shark-port

PC-side profile derivation for [Shark-en-port](../README.md).

## Status

Early Phase 1. The CLI works for the currently implemented engine adapters;
the output is a candidate profile, not a support promise.

## Requirements

- Python 3.10+
- `capstone` and `lz4` (`pip install -e .` installs both)
- an exact Android `boot.img` for the device

## Usage

```bash
cd port
python -m pip install -e .
shark-port inspect /path/to/boot.img
shark-port derive /path/to/boot.img -o profile.json --device "My device"
```

`inspect` prints:

```text
kernel release
engine name
boot.img SHA-256
raw Image SHA-256
Linux version line
```

`derive` additionally writes:

```text
profile.json
  profile     BTF offsets, call sites, data symbols
  sites       timer / copy allocator call sites
  extractor   tail of the BTF/kallsyms log
```

## Engines

The first adapter covers the 6.12.x `k61269` profile. The schema is shared, but
each engine has different required fields and code paths.

## Limitations

- Compression support is currently raw Image, gzip, xz and LZ4. Zstd is rejected.
- Full OTA / `payload.bin` processing is not implemented yet.
- A generated profile must still be tested on the device. The script cannot
  prove that the exploit will be stable.
- A wrong profile can panic or bootloop the device. Keep a full OTA and a
  recovery path.

## Tests

```bash
PYTHONPATH=. python -m unittest discover -s tests -v
```
