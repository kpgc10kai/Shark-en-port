"""Command-line entry point for the Shark-en porting toolkit."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .bootimg import BootImageError, extract_kernel
from .compare import CompareError, compare, load
from .derive import DeriveError
from .engines import ProfileError, build_profile, select_engine
from .payload import PayloadError
from . import pipeline
from . import port as port_tool
from .build import BuildError, build_apk
from .native import NativePatchError, add_native_profile, preview
from .native_build import NativeBuildError, build_all as build_native
from .k61157 import K61157Error, write_snippet
from . import adb
from .validate import ValidationError, validate
from .wire import to_wire
from .verify import VerifyError, verify_logs
from .run3 import RunError, run_cycle
from .diagnose import classify_reboot_reason, diagnose
from . import support


def _check_kernel(kernel, expected: str | None) -> None:
    if expected and kernel.release != expected:
        raise ProfileError(
            f"kernel mismatch: boot.img={kernel.release!r} expected={expected!r}"
        )


def _inspect(args: argparse.Namespace) -> int:
    kernel = extract_kernel(args.boot)
    _check_kernel(kernel, args.expect_kernel)
    engine = select_engine(kernel.release)
    print(
        json.dumps(
            {
                "kernel": kernel.release,
                "engine": engine.name,
                "boot_sha256": kernel.boot_sha256,
                "image_sha256": kernel.image_sha256,
                "version_line": kernel.version_line,
            },
            indent=2,
        )
    )
    return 0


def _derive(args: argparse.Namespace) -> int:
    kernel = extract_kernel(args.boot)
    _check_kernel(kernel, args.expect_kernel)
    profile = build_profile(kernel, str(Path(args.boot).resolve()))
    if args.device:
        profile["device"] = args.device
    if args.wire:
        profile = to_wire(profile)
    text = json.dumps(profile, indent=2) + "\n"
    if args.output:
        Path(args.output).write_text(text)
        print(f"wrote {args.output}")
    else:
        print(text, end="")
    return 0


def _validate(args: argparse.Namespace) -> int:
    errors = validate(load(args.profile))
    if errors:
        print("profile is invalid:", file=sys.stderr)
        for error in errors:
            print(f"  {error}", file=sys.stderr)
        return 1
    print("profile is valid")
    return 0


def _port(args: argparse.Namespace) -> int:
    report = port_tool.run(args.boot, args.device, args.baseline, args.baselines_dir, args.repo, args.no_baseline)
    if args.report:
        Path(args.report).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(report["explanation"])
        print()
        print("Next command:")
        print(report["next"])
    return 0


def _verify_cycle(args: argparse.Namespace) -> int:
    run_cycle(args.out, args.package, args.serial, args.apk)
    return 0


def _k61157_snippet(args: argparse.Namespace) -> int:
    kernel = extract_kernel(args.boot)
    profile = build_profile(kernel, str(Path(args.boot).resolve()))
    out = write_snippet(profile, args.out)
    print(f"wrote {out}")
    print("Add the block to experiments/ic-timer-lpe/core/profiles.h and build with:")
    print("  core/build.sh <out> port_<hash>_61157")
    return 0


def _support_request(args: argparse.Namespace) -> int:
    report = port_tool.run(args.boot, args.device, args.baseline, args.baselines_dir, args.repo, args.no_baseline)
    title = support.title(report, args.model)
    text = support.render(report, args.logs, args.model, args.build, args.ota)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"wrote {out}")
    print(f"title: {title}")
    if args.open:
        print(support.open_issue(out, title))
    return 0


def _diagnose_log(args: argparse.Namespace) -> int:
    report = diagnose(args.logs)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"runs={report['runs']} success={report['successes']} fail={report['failures']}")
        print(f"stages: {', '.join(report['stages']) or '-'}")
        print(f"classification: {report['classification']}")
        print(f"candidate fields: {', '.join(report['fields']) or '-'}")
        print(f"action: {report['action']}")
    return 0


def _native_build(args: argparse.Namespace) -> int:
    result = build_native(args.repo, args.ndk)
    print(f"native libs: {len(result['libs'])}")
    for name, digest in result['libs'].items():
        print(f"  {name}  {digest}")
    return 0


def _device_reboot_reason(args: argparse.Namespace) -> int:
    info = adb.reboot_reason(args.serial)
    print(f"reason: {info['reason']}")
    print(f"class: {classify_reboot_reason(info['reason'])}")
    print(f"history: {info['history']}")
    return 0


def _device_install(args: argparse.Namespace) -> int:
    print(adb.install(args.apk, args.serial))
    return 0


def _device_launch(args: argparse.Namespace) -> int:
    print(adb.launch(args.package, args.serial))
    return 0


def _device_pull(args: argparse.Namespace) -> int:
    print(adb.pull_logs(args.package, args.out, args.serial))
    return 0


def _verify_log(args: argparse.Namespace) -> int:
    report = verify_logs(args.logs)
    for result in report["results"]:
        state = "OK" if result["ok"] else "FAIL: " + ", ".join(result["failed"])
        print(f"{result['path']}: {state}")
    print(f"valid={report['valid']}/{report['total']} 3/3={report['three_of_three']}")
    return 0 if report["three_of_three"] else 1


def _pipeline(args: argparse.Namespace) -> int:
    report = pipeline.run(args.boot, args.baseline, args.device, args.no_baseline)
    pipeline.write_report(report, args.report)
    print(
        f"{report['kernel']}\n"
        f"engine={report['engine']} classification={report['classification']}\n"
        f"{report['recommended_action']}",
        file=sys.stderr,
    )
    if args.preview_native:
        if report["classification"] not in ("same-layout", "new-profile"):
            raise pipeline.PipelineError("--preview-native needs a same-layout or new profile")
        print(preview(report["profile"]))
        print("mapping:", pipeline.mapping_line(report["profile"]["kernel"], report["profile"]["engine"]))
        return 0
    if args.apply:
        if report["classification"] != "exact":
            raise pipeline.PipelineError("mapping patch is only automatic for an exact profile")
        if not args.repo:
            raise pipeline.PipelineError("--apply requires --repo")
        print(pipeline.apply_mapping(args.repo, report["profile"], args.backup))
    if args.apply_native:
        if report["classification"] not in ("same-layout", "new-profile"):
            raise pipeline.PipelineError("--apply-native needs a same-layout or new profile")
        if not args.repo:
            raise pipeline.PipelineError("--apply-native requires --repo")
        print(add_native_profile(args.repo, report["profile"], args.backup))
        print(pipeline.apply_mapping(args.repo, report["profile"], args.backup))
    if args.build_native:
        if not args.repo:
            raise pipeline.PipelineError("--build-native requires --repo")
        report["native_build"] = build_native(args.repo, args.ndk)
        pipeline.write_report(report, args.report)
    if args.build:
        if not args.repo:
            raise pipeline.PipelineError("--build requires --repo")
        build = build_apk(
            args.repo,
            version_name=args.version_name,
            version_code=args.version_code,
            variant=args.variant,
            keystore=args.keystore,
            store_password=os.environ.get("SHARK_STORE_PASSWORD"),
            key_alias=os.environ.get("SHARK_KEY_ALIAS"),
            key_password=os.environ.get("SHARK_KEY_PASSWORD"),
        )
        report["build"] = build
        pipeline.write_report(report, args.report)
        print(f"APK: {build['apk']}\nSHA-256: {build['sha256']}")
    return 0


def _compare(args: argparse.Namespace) -> int:
    errors = compare(load(args.profile), load(args.baseline))
    if errors:
        print("profile does not match baseline:", file=sys.stderr)
        for error in errors:
            print(f"  {error}", file=sys.stderr)
        return 1
    print("profile matches baseline")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="shark-port",
        description="Derive and validate Shark-en profiles from an Android boot image.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    inspect = sub.add_parser("inspect", help="show kernel identity and engine")
    inspect.add_argument("boot")
    inspect.add_argument("--expect-kernel", help="fail unless this exact uname -r matches")
    inspect.set_defaults(func=_inspect)

    derive = sub.add_parser("derive", help="derive a profile JSON from boot.img")
    derive.add_argument("boot")
    derive.add_argument("--expect-kernel", help="fail unless this exact uname -r matches")
    derive.add_argument("-o", "--output")
    derive.add_argument("--device", help="optional device label for the profile")
    derive.add_argument("--wire", action="store_true", help="emit addresses as hex strings for the app")
    derive.set_defaults(func=_derive)

    compare_parser = sub.add_parser("compare", help="compare a profile JSON with a baseline")
    compare_parser.add_argument("profile")
    compare_parser.add_argument("baseline")
    compare_parser.set_defaults(func=_compare)

    pipeline_parser = sub.add_parser("pipeline", help="derive, compare and classify a port candidate")
    pipeline_parser.add_argument("boot")
    pipeline_parser.add_argument("--baseline")
    pipeline_parser.add_argument("--device")
    pipeline_parser.add_argument("--report")
    pipeline_parser.add_argument("--repo", help="Shark-en checkout for --apply")
    pipeline_parser.add_argument("--apply", action="store_true", help="add the PROFILE_BY_RELEASE mapping for an exact profile")
    pipeline_parser.add_argument("--apply-native", action="store_true", help="add a same-layout native table entry and mapping")
    pipeline_parser.add_argument("--no-baseline", action="store_true", help="derive an unclassified new profile")
    pipeline_parser.add_argument("--preview-native", action="store_true", help="print the native entry without writing")
    pipeline_parser.add_argument("--backup", action="store_true", help="keep .shark-port.bak before patching")
    pipeline_parser.add_argument("--build-native", action="store_true", help="rebuild native jniLibs from --repo")
    pipeline_parser.add_argument("--ndk", help="Android NDK path")
    pipeline_parser.add_argument("--build", action="store_true", help="build an APK from --repo")
    pipeline_parser.add_argument("--variant", choices=["debug", "release"], default="debug")
    pipeline_parser.add_argument("--version-name", default="0.1.0-port")
    pipeline_parser.add_argument("--version-code", type=int, default=9001)
    pipeline_parser.add_argument("--keystore", help="release keystore path")
    pipeline_parser.set_defaults(func=_pipeline)

    verify_parser = sub.add_parser("verify-log", help="check three clean-boot logs for 3/3")
    verify_parser.add_argument("logs", nargs="+")
    verify_parser.set_defaults(func=_verify_log)

    native_parser = sub.add_parser("native-build", help="build native jniLibs")
    native_parser.add_argument("--repo", required=True)
    native_parser.add_argument("--ndk")
    native_parser.set_defaults(func=_native_build)

    diag_parser = sub.add_parser("diagnose-log", help="classify failure logs")
    diag_parser.add_argument("logs", nargs="+")
    diag_parser.add_argument("--json", action="store_true")
    diag_parser.set_defaults(func=_diagnose_log)

    support_parser = sub.add_parser("support-request", help="write an owner support request")
    support_parser.add_argument("boot")
    support_parser.add_argument("--baseline")
    support_parser.add_argument("--baselines-dir")
    support_parser.add_argument("--no-baseline", action="store_true")
    support_parser.add_argument("--device")
    support_parser.add_argument("--repo")
    support_parser.add_argument("--logs", nargs="*")
    support_parser.add_argument("--model")
    support_parser.add_argument("--build")
    support_parser.add_argument("--ota")
    support_parser.add_argument("--out", default="owner-port-request.md")
    support_parser.add_argument("--open", action="store_true")
    support_parser.set_defaults(func=_support_request)

    k61157_parser = sub.add_parser("k61157-snippet", help="generate a K61157 profiles.h block")
    k61157_parser.add_argument("boot")
    k61157_parser.add_argument("-o", "--out", default="k61157-profile.h")
    k61157_parser.set_defaults(func=_k61157_snippet)

    cycle_parser = sub.add_parser("verify-cycle", help="interactive 3/3 runner")
    cycle_parser.add_argument("--out", default="logs/3x")
    cycle_parser.add_argument("--package", default="com.shark.kty.port")
    cycle_parser.add_argument("--serial")
    cycle_parser.add_argument("--apk", help="optional APK to install first")
    cycle_parser.set_defaults(func=_verify_cycle)

    port_parser = sub.add_parser("port", help="dry-run analysis for a new profile")
    port_parser.add_argument("boot")
    port_parser.add_argument("--device")
    port_parser.add_argument("--baseline")
    port_parser.add_argument("--no-baseline", action="store_true")
    port_parser.add_argument("--baselines-dir")
    port_parser.add_argument("--repo")
    port_parser.add_argument("--report")
    port_parser.add_argument("--json", action="store_true")
    port_parser.set_defaults(func=_port)

    device_parser = sub.add_parser("device", help="ADB install / launch / pull logs")
    device_sub = device_parser.add_subparsers(dest="device_command", required=True)
    reason_parser = device_sub.add_parser("reboot-reason")
    reason_parser.add_argument("--serial")
    reason_parser.set_defaults(func=_device_reboot_reason)
    install_parser = device_sub.add_parser("install")
    install_parser.add_argument("apk")
    install_parser.add_argument("--serial")
    install_parser.set_defaults(func=_device_install)
    launch_parser = device_sub.add_parser("launch")
    launch_parser.add_argument("--package", default="com.shark.kty.port")
    launch_parser.add_argument("--serial")
    launch_parser.set_defaults(func=_device_launch)
    pull_parser = device_sub.add_parser("pull-logs")
    pull_parser.add_argument("--package", default="com.shark.kty.port")
    pull_parser.add_argument("--out", default="logs")
    pull_parser.add_argument("--serial")
    pull_parser.set_defaults(func=_device_pull)

    validate_parser = sub.add_parser("validate", help="validate a profile JSON without a baseline")
    validate_parser.add_argument("profile")
    validate_parser.set_defaults(func=_validate)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (BootImageError, DeriveError, ProfileError, CompareError, PayloadError, ValidationError, pipeline.PipelineError, BuildError, VerifyError, adb.AdbError, NativePatchError, port_tool.PortError, K61157Error, RunError, NativeBuildError, support.SupportError) as exc:
        print(f"shark-port: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
