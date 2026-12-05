# Tool verification (Shark-en-port)

Date: 2026-12-05

This is a check of `shark-port` itself, not of a device exploit run.

## Environment

```text
Device   OnePlus 12 CPH2573
Build    CPH2573_17.0.0.100(EX01)
Kernel   6.1.157-android14-11-o-g3d5d51510424
Engine   k61157
APK      0.1.0-port (versionCode 9001, package com.shark.kty.port)
```

## Results

### T1: inspect / derive

```bash
shark-port inspect boot_CPH2573_17.0.0.100.img
shark-port port boot_CPH2573_17.0.0.100.img
```

Result:

```text
engine   k61157
baseline k61157-op12
profile  exact
mapping  already present
next     --build
```

Pass.

### T2: same-layout classification and next command

```bash
shark-port port boot_CPH2745_17.0.1.201.img \
  --baseline baselines/k61269-g242.json
```

Result:

```text
engine k61269
result same-layout
next   --apply-native
```

Pass.

### T3: native patch generation

Run against a temporary copy of the repository:

```bash
shark-port pipeline boot_CPH2745_17.0.1.201.img \
  --baseline baselines/k61269-g242.json \
  --repo /tmp/shark-port-native-test \
  --apply-native
```

Result:

```text
native profile added
mapping added
```

The generated `K61269_plant.c` contains the new kernel, timer/copy sites and
data symbols; the mapping line was added. The real repository was not modified.

Pass.

### T4: APK build

```bash
shark-port pipeline ... --repo Shark-en-port --build
```

Result:

```text
APK: app/app/build/outputs/apk/debug/app-debug.apk
package com.shark.kty.port
versionCode 9001
versionName 0.1.0-port
```

Pass.

### T5: install / launch

```text
adb install -r app-debug.apk   → Success
am start ... MainActivity     → app opens
```

Pass. The port build shows no official Shark-en update dialog after the
`ENABLE_UPDATE_CHECK=false` change.

### T6: log collection

`device pull-logs` initially found only `binder-request` in the external data
directory. The tool then fell back to the debuggable app's internal history:

```text
pulled 1 debug history log(s)
```

Pass for a debuggable build.

### T7: strict log verification

The OP12 history log contains:

```text
RESULT=SUCCESS
exploit exit=0
KernelSU module loaded
```

but not a literal `context=u:r:ksu:s0` line or a standalone `Enforcing` line.
`verify-log` therefore reports:

```text
FAIL: uid_ksu, enforcing
```

At runtime:

```text
su -c id    → uid=0(root) ... context=u:r:ksu:s0
getenforce → Enforcing
```

The strict result is intentional: the exported log alone does not prove the
KernelSU context. The log also contains a non-fatal warning:

```text
[ksu] stage incomplete: init stage failed
```

This run is not counted toward 3/3. The next action is a clean reboot and a
fresh run, or an app logging fix that records the post-handoff context.


### T-D: K61157 core build

A temporary copy of `experiments/ic-timer-lpe/core` received the generated
`k61157-profile.h` block and the selector was added to the default condition.
Built with the Android NDK 29 clang wrapper:

```bash
aarch64-linux-android29-clang -O2 -static -pthread -Wall -Wextra \
  -DIC_PROFILE_PORT_CF905E0F_61157 -DIC_SYMS_HAVE_ZLIB \
  timer98260.c ic_syms.c -lz -o t98260
```

Result:

```text
K61157 core build OK
```

The `TODO` values (`TP_STATIC`, `KIT_IT_OFF`, cred offsets, task size) still
need runtime confirmation. The build proves the generated block is syntactically
and structurally usable, not that it roots a device.

### T-E: exact boot, not just the same uname

Two OP13 boot images reported the same kernel release:

```text
CPH2653_17.0.1.202   wrong build, fake-cred failed (EXIT=13)
CPH2649_17.0.0.102   exact, matched k66118-cph2653-eu
```

`uname -r` alone was not enough. The generated profile from the wrong build
failed at fake-cred; the exact build matched the baseline exactly.

A cleanroom test built the exact profile with `--no-baseline`, native-build and
APK install (`0.1.0-cleanroom-op13b`, versionCode 9500). The device showed the
correct kernel and `CVE-2026-98260-6.6.118`; the One-click run is pending the
Shizuku/ADB backend authorization.

### T-F: cleanroom exact OP13 run

After using the exact `CPH2649_17.0.0.102` boot, the cleanroom test APK
recognized the device and completed One-click:

```text
PLANT_CRED_OK
LATE_LOAD_RC=0
MODULE_LOADED
uid=0(root) ... context=u:r:ksu:s0
Enforcing
exploit exit=0
RESULT=SUCCESS
EXIT=0
```

The log carries a `HH:MM:SS` prefix, so `verify-log` was corrected to accept a
timestamped standalone `Enforcing` line. The run now passes strict verification
(1/1; 3/3 still needs two more clean boots).

## Unit tests

```text
python -m unittest discover -s tests
Ran 36 tests
OK
```


## Dummy unknown-profile tests

These tests use temporary directories; the main baselines and app mapping stay
unchanged.

### T-A: no baseline

```bash
shark-port port boot_CPH2573.img --baselines-dir /tmp/empty-baselines
```

Result:

```text
shark-port: no baseline for engine k61157 under /tmp/empty-baselines
```

Pass: the tool refuses to guess.

### T-B: synthetic same-layout

A copy of the OP12 baseline with only `timer_site`, `timer_low21` and
`copy_low21` changed:

```bash
shark-port port boot_CPH2573.img \
  --baselines-dir /tmp/mutated-baselines
```

Result:

```text
Result : same-layout
Layout : same
Next   : shark-port k61157-snippet ...
```

The generated block passed `clang -E -target aarch64-linux-android29`.
Pass for classification and generation.

### T-C: exact but unmapped

A temporary copy of `MainActivity.kt` with the OP12 `g3d5d51510424` line removed:

```text
before: exact, mapping absent
--apply: mapping added
after:  exact, mapping present, next --build
```

Pass. The real app mapping was not modified.

These tests prove the decision, generation and mapping paths. They do not prove
that a synthetic profile works on hardware.

## Pending

```text
- real 3/3 check with verify-cycle
- compile the generated native entry in a full build
- K61157 core build with the generated profile block
- decide whether verify-log should accept an external `su` check
```
