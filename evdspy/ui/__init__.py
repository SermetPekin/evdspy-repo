"""Streamlit explorer for EVDS series (``evdspy ui``)."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Optional, Sequence

APP_PATH = Path(__file__).with_name("app.py")


def launch(port: Optional[int] = None, extra_args: Sequence[str] = ()) -> int:
    """Start the evdspy Streamlit app and block until it exits."""
    cmd = [sys.executable, "-m", "streamlit", "run", str(APP_PATH)]
    if port is not None:
        cmd += ["--server.port", str(port)]
    cmd += list(extra_args)
    try:
        return subprocess.call(cmd)
    except KeyboardInterrupt:
        return 0


__all__ = ["APP_PATH", "launch"]
