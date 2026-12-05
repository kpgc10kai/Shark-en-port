"""Command-line entry point for the Shark-en porting toolkit."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .bootimg import BootImageError, extract_kernel
from .compare import CompareError, compare, load
from .derive import DeriveError
from .engines import ProfileError, build_profile, select_engine
from .payload import PayloadError
from .validate import ValidationError, validate
from .wire import to_wire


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

    validate_parser = sub.add_parser("validate", help="validate a profile JSON without a baseline")
    validate_parser.add_argument("profile")
    validate_parser.set_defaults(func=_validate)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (BootImageError, DeriveError, ProfileError, CompareError, PayloadError, ValidationError) as exc:
        print(f"shark-port: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
