"""Streamlit explorer for EVDS series (``evdspy ui`` / ``evdspy app``)."""
from __future__ import annotations

import subprocess
import sys
import types
from pathlib import Path
from typing import Optional, Sequence

APP_PATH = Path(__file__).with_name("app.py")
MIN_PYTHON = (3, 11)


def unavailable_reason() -> Optional[str]:
    """Why the web app can't run here, or ``None`` if it can."""
    if sys.version_info < MIN_PYTHON:
        return (
            "The evdspy web app needs Python 3.11 or newer (it is built on Streamlit, "
            f"which no longer supports Python {sys.version_info[0]}.{sys.version_info[1]}). "
            "Everything else in evdspy works on this Python version."
        )
    try:
        import streamlit  # noqa: F401
    except ImportError:
        return "The evdspy web app needs Streamlit. Install it with: pip install 'streamlit>=1.68.0'"
    return None


def launch(port: Optional[int] = None, extra_args: Sequence[str] = ()) -> int:
    """Start the evdspy Streamlit app and block until it exits."""
    reason = unavailable_reason()
    if reason:
        print(reason, file=sys.stderr)
        return 1
    cmd = [sys.executable, "-m", "streamlit", "run", str(APP_PATH)]
    if port is not None:
        cmd += ["--server.port", str(port)]
    cmd += list(extra_args)
    try:
        return subprocess.call(cmd)
    except KeyboardInterrupt:
        return 0


class _CallableUIModule(types.ModuleType):
    def __call__(self, port: Optional[int] = None, extra_args: Sequence[str] = ()) -> int:
        return launch(port=port, extra_args=extra_args)


sys.modules[__name__].__class__ = _CallableUIModule

__all__ = ["APP_PATH", "MIN_PYTHON", "launch", "unavailable_reason"]
