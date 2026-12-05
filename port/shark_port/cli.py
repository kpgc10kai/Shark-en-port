"""Command-line entry point for the Shark-en porting toolkit."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .bootimg import BootImageError, extract_kernel
from .derive import DeriveError
from .engines import ProfileError, build_profile, select_engine


def _inspect(args: argparse.Namespace) -> int:
    kernel = extract_kernel(args.boot)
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
    profile = build_profile(kernel, str(Path(args.boot).resolve()))
    if args.device:
        profile["device"] = args.device
    text = json.dumps(profile, indent=2) + "\n"
    if args.output:
        Path(args.output).write_text(text)
        print(f"wrote {args.output}")
    else:
        print(text, end="")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="shark-port",
        description="Derive and validate Shark-en profiles from an Android boot image.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    inspect = sub.add_parser("inspect", help="show kernel identity and engine")
    inspect.add_argument("boot")
    inspect.set_defaults(func=_inspect)

    derive = sub.add_parser("derive", help="derive a profile JSON from boot.img")
    derive.add_argument("boot")
    derive.add_argument("-o", "--output")
    derive.add_argument("--device", help="optional device label for the profile")
    derive.set_defaults(func=_derive)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (BootImageError, DeriveError, ProfileError) as exc:
        print(f"shark-port: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
