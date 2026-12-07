# ------------------------------------------------------
#
#       evdspy — Python SDK for CBRT EVDS3
#
# ------------------------------------------------------
from evdspy.__version__ import __version__
from evdspy.cli import console_main
from evdspy.EVDSlocal.common.clear_cache_folder import clear_cache
from evdspy.EVDSlocal.index_requests.catalog import (
    get_categories,
    get_datagroups,
    search_datagroups,
    search_series,
)
from evdspy.EVDSlocal.index_requests.client import EvdsClient
from evdspy.EVDSlocal.index_requests.get_series_indexes import get_series
from evdspy.EVDSlocal.index_requests.get_series_indexes_exp import (
    Result,
    get_metadata,
    get_series_exp,
)
from evdspy.EVDSlocal.index_requests.get_series_indexes_utils import (
    correct_types,
    default_end_date_fnc,
    default_start_date_fnc,
)
from evdspy.EVDSlocal.messages.error_classes import (
    EvdsAuthError,
    EvdsEmptyDataError,
    EvdsError,
    EvdsRequestError,
)


def app(port=None, extra_args=()):
    """Launch the local Streamlit EVDS3 explorer (alias for ``evdspy.ui``)."""
    from evdspy.ui import launch

    return launch(port=port, extra_args=extra_args)


def __getattr__(name: str):
    if name == "ui":
        import evdspy.ui as _ui_mod

        return _ui_mod
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__():
    return sorted(set(globals()) | set(__all__))


__all__ = [
    "__version__",
    "EvdsClient",
    "get_series",
    "get_series_exp",
    "get_metadata",
    "get_categories",
    "get_datagroups",
    "search_datagroups",
    "search_series",
    "Result",
    "EvdsError",
    "EvdsAuthError",
    "EvdsEmptyDataError",
    "EvdsRequestError",
    "clear_cache",
    "default_start_date_fnc",
    "default_end_date_fnc",
    "correct_types",
    "ui",
    "app",
    "console_main",
]
