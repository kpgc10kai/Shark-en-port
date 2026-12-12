# Shark-en kernel coverage in Shark-en-port

The port app mirrors every kernel release that Shark-en `main` currently maps.

## Added with this sync

```text
OnePlus 16 (PYB110) .301
6.18.21-android17-5-g5489049a8442-ab16881216-4k
  -> WACOM61821R / libk61821r.so --mode=real_cred

PMA110 .300 (experimental)
6.12.69-android16-6-gb1d12d482d76-ab16966461-4k
  -> CVE61269 / libk61269.so
  -> gated by ALLOW_EXPERIMENTAL_PROFILES
```

## Coverage check

```text
Shark-en PROFILE_BY_RELEASE entries: 44
Shark-en-port entries:               44
missing:                             0
```

## Native libraries

```text
libk61821r.so  added
libk61269.so   refreshed from Shark-en main
libv2562.so    already imported
```

## Limits

```text
- host build only
- no on-device 3/3
- PMA110 remains experimental in the port build
```