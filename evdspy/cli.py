"""Minimal stdlib-only command-line interface for evdspy."""

from __future__ import annotations

import argparse
from typing import Optional, Sequence

from evdspy.__version__ import __version__
from evdspy.EVDSlocal.common.clear_cache_folder import clear_cache


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="evdspy",
        description=(
            "evdspy — Lightweight Python SDK for CBRT EVDS3 data & metadata. "
            "For an interactive UI, formula playground, or AI-guided discovery, "
            "see evdschat (https://github.com/SermetPekin/evdschat)."
        ),
    )
    parser.add_argument(
        "-V",
        "--version",
        action="version",
        version=f"evdspy {__version__}",
    )
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("version", help="Print the installed evdspy version.")
    sub.add_parser("clear-cache", help="Clear cached EVDS3 JSON responses (~/.cache/evdspy).")
    sub.add_parser("help", help="Show CLI usage and Python quickstart.")
    return parser


def console_main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.command == "version":
        print(f"evdspy {__version__}")
        return 0

    if args.command == "clear-cache":
        clear_cache()
        print("Cleared ~/.cache/evdspy.")
        return 0

    parser.print_help()
    return 0


__all__ = ["console_main"]
