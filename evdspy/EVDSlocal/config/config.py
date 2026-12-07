from abc import ABC
from dataclasses import dataclass
from pathlib import Path
import sys

from evdspy.__version__ import __version__


def check_if_this_is_pytest() -> bool:
    if len(sys.argv) > 0:
        return "pytest" in str(Path(sys.argv[0]).stem)
    return False


def get_develop_vers_main() -> str:
    return __version__


def version_raw() -> str:
    return __version__


@dataclass
class ConfigBase(ABC):
    current_mode_is_test: bool = check_if_this_is_pytest()
    projectName: str = "evdspy"
    version: str = version_raw()


config = ConfigBase()

__all__ = [
    "ConfigBase",
    "config",
    "check_if_this_is_pytest",
]
