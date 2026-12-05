# PC port workflow (Phase 2-A)

This is the PC-assisted workflow for a profile that is not yet in the app.

Phase 2-A covers:

```text
1. prepare a stock boot.img / OTA
2. derive a profile
3. compare it with a known baseline
4. inspect differences and classify the candidate
5. add a mapping (or a native profile when required)
6. build an APK on the PC
7. verify 3/3 on the device (PC installs and checks logs; taps/reboots are manual)
```

Step 7 is intentionally **PC-assisted**, not fully automatic. The PC installs
the APK, guides the clean-boot sequence, and checks the exported logs; the user
performs the One-click and reboot.

## 0. Scope

The tool can analyze a device that belongs to one of these engine families:

```text
k61157  6.1.157
k61258  6.12.58
k61269  6.12.x
k66118  6.6.118 / 6.6.127
k61821  6.18.x
```

A new kernel family, a new exploit chain, or a different BTF layout still
requires code work. The tool reports that case instead of pretending it can
generate a profile.

## 1. Prerequisites

PC:

- Python 3.10+
- `shark-port` installed from `port/`
- Android SDK (platform 37, build-tools 37.0.0, platform-tools)
- JDK 21
- `adb`
- Windows: Git Bash (the Gradle wrapper is a shell script)

Device:

- stock boot image or full OTA for the exact build
- USB debugging
- the device is not rooted yet (root is the result being tested)
- a way to recover: stock boot/OTA, recovery, or vendor flasher

## 2. Install the CLI

```bash
cd port
python -m pip install -e .
shark-port --help
```

Windows PowerShell:

```powershell
cd port
py -m pip install -e .
shark-port --help
```

## 3. Prepare the input

Prefer one of:

```text
boot.img                       exact stock boot partition
ota.zip                        full OTA containing payload.bin
payload.bin                    extracted from the OTA
```

Use the exact firmware build. Do not use a patched Magisk/KernelSU boot image
for the input; the kernel may be readable, but the container SHA and ramdisk are
not the stock ones.

Record:

```text
device model / codename
build display ID
security patch
SHA-256 of the input file
```

## 4. Derive and compare

```bash
shark-port pipeline boot.img \
  --baseline baselines/k61269-g242.json \
  --device "My device" \
  --report report.json
```

The report contains:

```text
kernel
engine
classification
differences
recommended_action
profile
```

The input can also be an OTA:

```bash
shark-port pipeline ota.zip --baseline ... --report report.json
```

## 5. First look with `shark-port port`

For a human-readable dry run, let the tool choose a baseline:

```bash
shark-port port boot.img --device "My device" --repo /path/to/Shark-en
```

It prints:

```text
kernel / engine / input SHA
selected baseline
exact / same-layout / different-layout
field-level differences
next command
```

It does not modify the repository. Pass `--baseline` to force a specific
baseline, or `--json` for scripting.

## 5. Unknown profile with no baseline

If the device or firmware has no baseline at all:

`ash
shark-port port boot.img --no-baseline
`

The result is 
ew-profile, not xact or same-layout. The tool prints the
derived fields and the supported next action:

`ash
# K61269 / K61258 / K66118 / K61821
shark-port pipeline boot.img --no-baseline \
  --repo /path/to/Shark-en --apply-native --preview-native

# K61157
shark-port k61157-snippet boot.img -o k61157-profile.h
`

A new profile is not verified until it is built and tested on the matching
device. --no-baseline does not skip that step.

## 5. Read the classification

### `exact`

Every field present in the baseline matches.

```text
recommended action:
  add a PROFILE_BY_RELEASE mapping; no native profile change needed
```

Apply the mapping automatically:

```bash
shark-port pipeline boot.img \
  --baseline baselines/k61269-g242.json \
  --repo /path/to/Shark-en \
  --apply
```

The command refuses to patch anything except an `exact` profile. If the kernel
is already present, it prints `already mapped`.

### `same-layout`

The BTF layout matches, but one or more sites/data symbols differ.

```text
recommended action:
  add a native profile entry with the new sites/data, then map it
```

This is the common case for a new firmware build of an already-supported
device. The native profile table must be edited in the relevant engine.

Automatic for `k61269` / `k61258` / `k66118` / `k61821`:

```bash
shark-port pipeline boot.img \
  --baseline baselines/k61269-g242.json \
  --repo /path/to/Shark-en \
  --apply-native
```

It appends the table entry and the `PROFILE_BY_RELEASE` mapping. Review the
generated C diff before release.

`k61157` is a compile-time profile. Generate a reviewable block:

```bash
shark-port k61157-snippet boot.img -o k61157-profile.h
```

Add the block to `experiments/ic-timer-lpe/core/profiles.h`, add the macro to
the selector list, then build the core:

```bash
core/build.sh /tmp/t98260 port_<hash>_61157
```

Values marked `TODO` were not derived from the Image; review them before
building. Replace the app's `libk61157.so` only after the core builds and the
profile is validated.

Then rebuild.

`k61157` is different: its profiles are compile-time macros in
`profiles.h`, so a new layout may need a new profile definition and library.

### `different-layout`

A BTF field differs (task/cred/timer layout). Do not reuse the baseline.
Stop and review:

```bash
shark-port compare profile.json baselines/xxx.json
```

This case needs profile/engine work; the pipeline does not auto-patch it.

## 6. Build the APK

```bash
export ANDROID_HOME="$HOME/Android/Sdk"
export ANDROID_SDK_ROOT="$ANDROID_HOME"

shark-port pipeline boot.img \
  --baseline baselines/k61269-g242.json \
  --repo /path/to/Shark-en-port \
  --build \
  --version-name 0.1.0-port \
  --version-code 9001
```

The result is a debug-signed `com.shark.kty.port` APK:

```text
<repo>/app/app/build/outputs/apk/debug/app-debug.apk
```

The command prints the APK path and SHA-256. The report's `build` object has the
same values.

Windows: install Git Bash, or create `app/gradlew.bat`. The wrapper is a shell
script and cannot be launched directly by Python on Windows.

The generated C is not automatically part of the prebuilt .so files. Rebuild
the native runners before the APK:

`ash
shark-port pipeline ... --repo /path/to/Shark-en-port --build-native --build
`

--build-native runs xploit/build-all.sh (Cargo + NDK) and replaces
pp/src/main/jniLibs/arm64-v8a/lib*.so. On Windows it uses Git Bash and the
NDK's clang.exe with an explicit target/sysroot.

A release build is optional and needs a keystore:

```bash
export SHARK_STORE_PASSWORD=...
export SHARK_KEY_ALIAS=shark
export SHARK_KEY_PASSWORD=...

shark-port pipeline ... \
  --variant release \
  --keystore /path/to/port-release.p12 \
  --build ...
```

Do not publish a port APK as an official Shark-en release.

## 7. Install and run on the device

```bash
adb devices
shark-port device install app/app/build/outputs/apk/debug/app-debug.apk
shark-port device launch
```

Or use raw ADB:

```bash
adb install -r app/app/build/outputs/apk/debug/app-debug.apk
adb shell monkey -p com.shark.kty.port 1
```

After each run, pull the exported files:

```bash
shark-port device pull-logs --out logs/boot1
```

For a guided run, start the interactive 3/3 runner:

```bash
shark-port verify-cycle --apk app/app/build/outputs/apk/debug/app-debug.apk --out logs/3x
```

It prompts for each clean boot and One-click, pulls the logs, and resets the
count if a boot fails. The final report is `logs/3x/3x-report.json`.

Then, on the device:

```text
1. one clean boot
2. open Shark-en-port
3. exactly one One-click
4. export the Logs (Logs → Share / Export)
5. power off / reboot
6. repeat for three separate boots
```

Do not retry in the same boot. A reboot, hang, blank screen, park, or post-run
crash is a failed run.

## 8. Check 3/3

For each exported log:

```text
RESULT=SUCCESS
EXIT=0
exploit exit=0
uid=0(root) ... context=u:r:ksu:s0
Enforcing
KernelSU module loaded
```

A run is valid only if it was a separate clean boot and the device did not
reboot, hang, or crash after the run.

Check all three with the PC tool:

```bash
shark-port verify-log run1.txt run2.txt run3.txt
```

It checks `RESULT=SUCCESS`, `exploit exit=0`, `uid=0 ... u:r:ksu:s0`,
`Enforcing`, and `KernelSU module loaded`, and exits non-zero unless the result
is exactly 3/3.

Example manual checks:

```bash
grep -E 'RESULT=SUCCESS|EXIT=0|exploit exit=0' run1.txt
grep -E 'uid=0\\(root\\).*u:r:ksu:s0' run1.txt
grep -E '^Enforcing$' run1.txt
```

Logs are exported by the app. On a debuggable build, the live export is under:

```text
/sdcard/Android/data/com.shark.kty.port/files/
```

## 9. Record the result

Keep:

```text
device / build / kernel
boot.img or OTA SHA-256
pipeline report
APK SHA-256 / versionCode
three clean-boot logs
classification (exact / same-layout / different-layout)
```

A profile is not stable until three consecutive clean boots succeed.

## 10. Troubleshooting

### `gradlew not found` / `WinError 193`

Install Git Bash or add `app/gradlew.bat`. On Windows the wrapper is a shell
script.

### `set ANDROID_HOME/ANDROID_SDK_ROOT`

Install the Android SDK and export `ANDROID_HOME`, or create
`app/local.properties` with:

```properties
sdk.dir=C\\:\\\\Users\\\\you\\\\AppData\\\\Local\\\\Android\\\\Sdk
```

### `payload manifest is not JSON`

The payload uses a protobuf manifest. Current `shark-port` supports both JSON
and protobuf manifests. If it still fails, attach the exact OTA link; do not
guess offsets.

### `no BTF`

K61821 builds may omit BTF. The symbol-only path is used for K61821. Other
engines need BTF; report the missing input instead of borrowing another
profile.

### `same-layout` but no native table entry

The pipeline only auto-patches an `exact` mapping. Add the native table entry
manually, rebuild, and then add the mapping. Do not force `--apply`.

## Current limits

```text
- automatic native profile generation: not yet
- automatic 3/3 UI taps/reboots: intentionally not automated
- release signing: manual / CI
- new engine or different BTF layout: manual code work
```

The next PC-side additions are native profile patch generation and log
collection helpers. Step 7 remains PC-assisted by design.
