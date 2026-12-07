"""Command-line interface for evdspy."""

from __future__ import annotations

import argparse
from typing import Optional, Sequence

from evdspy.__version__ import __version__
from evdspy.EVDSlocal.common.clear_cache_folder import clear_cache


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="evdspy",
        description=(
            "evdspy — Python SDK & Streamlit explorer for CBRT EVDS3 data and metadata. "
            "Run `evdspy ui` or `evdspy app` to open the web explorer. "
            "For Formula DSL, seasonal adjustment, and AI + TCMB MCP discovery, "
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
    ui_parser = sub.add_parser(
        "ui",
        aliases=["app"],
        help="Launch the local Streamlit EVDS3 explorer (aliases: ui, app).",
    )
    ui_parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="Port for the Streamlit server (default: 8501).",
    )
    sub.add_parser("version", help="Print the installed evdspy version.")
    sub.add_parser("clear-cache", help="Clear cached EVDS3 JSON responses (~/.cache/evdspy).")
    sub.add_parser("help", help="Show CLI usage.")
    return parser


def console_main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _build_parser()
    raw_args = list(argv) if argv is not None else None
    args, extra = parser.parse_known_args(raw_args)

    if args.command in ("ui", "app"):
        from evdspy.ui import launch

        return launch(port=args.port, extra_args=extra)

    if extra:
        # Let argparse report unrecognized arguments for non-UI commands.
        parser.parse_args(raw_args)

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
