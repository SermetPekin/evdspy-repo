# ------------------------------------------------------
#
#       __init__
#                           package: evdspy @2022
# ------------------------------------------------------
from evdspy.__version__ import __version__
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

# CLI / interactive menu helpers are loaded lazily on first access so
# `from evdspy import get_series` stays fast and side-effect-free.
_LAZY_CLI_EXPORTS = frozenset(
    {
        "check",
        "cof",
        "console_main",
        "create_options_file",
        "create_series_file",
        "csf",
        "easy_setup",
        "get",
        "get_category_name",
        "get_datagroups_with_code",
        "get_df_datagroup",
        "get_series_list_of_subject",
        "h",
        "help_",
        "help_evds",
        "help_evdspy",
        "menu",
        "remove_cache",
        "save",
        "save_apikey",
        "setup",
        "setup_series",
        "setup_series_steps",
        "show",
        "version",
    }
)


def __getattr__(name: str):
    if name in _LAZY_CLI_EXPORTS:
        from evdspy.EVDSlocal.initial import load_commands_

        value = getattr(load_commands_, name)
        globals()[name] = value
        return value
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__():
    return sorted(
        (set(globals()) - {"_LAZY_CLI_EXPORTS"}) | set(__all__)
    )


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
    "save",
    "save_apikey",
    "menu",
    "setup",
    "easy_setup",
    "setup_series",
    "setup_series_steps",
    "check",
    "get",
    "show",
    "help_evds",
    "help_evdspy",
    "help_",
    "h",
    "create_series_file",
    "csf",
    "create_options_file",
    "cof",
    "remove_cache",
    "version",
    "console_main",
    "get_df_datagroup",
    "get_datagroups_with_code",
    "get_category_name",
    "get_series_list_of_subject",
]


