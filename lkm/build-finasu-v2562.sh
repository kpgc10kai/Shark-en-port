#!/bin/bash
# Build the FinaSU LKM for the vivo X300 Ultra 6.12.58 chain.
#
# Run inside the DDK image, with the FinaSU checkout mounted read-write so the
# build can drop objects next to the sources:
#
#   docker run --rm --privileged \
#     -v /path/to/FinaSU:/work/finasu \
#     -v /path/to/Shark/lkm:/scripts:ro -v "$PWD/out":/out \
#     -e GIT_CONFIG_COUNT=1 -e GIT_CONFIG_KEY_0=safe.directory \
#     -e GIT_CONFIG_VALUE_0=/work/finasu \
#     ghcr.io/ylarod/ddk-min:android16-6.12-20260828 \
#     /scripts/build-finasu-v2562.sh
#
# Source requirements:
#   - FinaSU v1.8.3, checked out with its .git present so KSU_VERSION is
#     derived from the commit count (33245, matching the 1.8.3 manager).
#   - lkm/finasu-late-load-cred.patch applied. Without it the module inherits
#     the loader's credential and cannot read the allowlist or
#     /data/system/packages.list when loaded late from a temporary-root agent.
#
# KSU_EXPECTED_SIZE/HASH describe the release manager certificate (CN=FolkSU),
# so the official 1.8.3 app is trusted without dynamic-manager authorization.
#
# The module is loaded with MODULE_INIT_IGNORE_VERMAGIC after every undefined
# symbol has been patched to an absolute address, so building against the
# neighbouring 6.12 GKI in the image is enough.
set -e
SRC=${SRC:-/work/finasu/kernel}
KDIR=${KDIR:-/opt/ddk/kdir/android16-6.12}
OUT=${OUT:-/out/finasu-kernelsu.ko}
SIG_SIZE=${SIG_SIZE:-0x2cc}
SIG_HASH=${SIG_HASH:-2d89b50aaf1db013c2b6738f973f48b62ea21a3a8d7216bfec3521065d448458}

export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
cd "$SRC"
make KDIR="$KDIR" CONFIG_KSU=m CC=clang \
    KSU_EXPECTED_SIZE="$SIG_SIZE" KSU_EXPECTED_HASH="$SIG_HASH" all \
    -j"$(nproc)"

cp "$SRC/kernelsu.ko" "$OUT"
llvm-strip -d "$OUT"
strings -a "$OUT" | grep -m1 'vermagic='
ls -l "$OUT"
