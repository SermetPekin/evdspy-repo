from enum import Enum
from typing import Optional, Union
import os

import traceback

from evdspy.EVDSlocal.config.dotenv import load_env
#
# try :
#
#     from dotenv import load_dotenv
#     load_dotenv()
# except Exception:
#
#     print("""[solution]
#           $ pip install python-dotenv
#           """)
#     traceback.print_exc()
#     raise ModuleNotFoundError()


"""
    ========================== load_env ==========================
"""
load_env()


def check_env(key_name: str, default_=None):
    value = os.getenv(key_name)
    if value:
        return value
    return default_


def default_start_date_fnc():
    return check_env("START_DATE", "01-01-2000")


def default_end_date_fnc():
    return check_env("END_DATE", "01-01-2100")


class AggregationType(Enum):
    """
    avg : "avg"
    min : "min"
    max : "max"
    first : "first"
    last : "last"
    sum : "sum"
    """

    avg = "avg"
    min = "min"
    max = "max"
    first = "first"
    last = "last"
    sum = "sum"

    def __str__(self):
        return self.value


class Formulas(Enum):
    """Formulas
    Level: 0
    Percentage change: 1
    Difference: 2
    Year-to-year Percent Change: 3
    Year-to-year Differences: 4
    Percentage Change Compared to End-of-Previous Year: 5
    Difference Compared to End-of-Previous Year : 6
    Moving Average: 7
    Moving Sum: 8
    """

    level = 0
    percentage_change = 1
    difference = 2
    year_to_year_percent_change = 3
    year_to_year_differences = 4
    percentage_change_compared = 5
    difference_compared = 6
    moving_average = 7
    moving_sum = 8

    def __str__(self):
        return self.value

    @classmethod
    def from_str(cls, string: str):
        """Converts a string to a corresponding enum member."""
        mapping = {
            "level": cls.level,
            "percentage change": cls.percentage_change,
            "difference": cls.difference,
            "year to year percent change": cls.year_to_year_percent_change,
            "year to year differences": cls.year_to_year_differences,
            "percentage change compared": cls.percentage_change_compared,
            "difference compared": cls.difference_compared,
            "moving average": cls.moving_average,
            "moving sum": cls.moving_sum,
        }
        normalized_string = string.lower().replace("_", " ").strip()
        if normalized_string in mapping:
            return mapping[normalized_string]
        else:
            raise ValueError(f"Unknown formula type: {string}")


class Frequency(Enum):
    daily = 1
    business = 2
    weekly = 3  # Friday
    semimonthly = 4
    monthly = 5
    quarterly = 6
    semiannually = 7
    annual = 8
    annually = 8

    def __str__(self):
        return self.value

    def __call__(self, *args, **kwargs):
        return f"&frequency={self.value}"


# Canonical frequency names, in EVDS code order (1..8).
FREQUENCY_NAMES = (
    "daily",
    "business",
    "weekly",
    "semimonthly",
    "monthly",
    "quarterly",
    "semiannually",
    "annually",
)

# Accepted spellings -> canonical name. Keys are compared after lower-casing and
# removing spaces, "-" and "_" (so "Semi-Annual", "half_yearly", "business day" all work).
FREQUENCY_ALIASES = {
    # daily (1)
    "daily": "daily", "day": "daily", "d": "daily",
    # business days (2)
    "business": "business", "businessday": "business", "businessdays": "business",
    "workday": "business", "workdays": "business", "b": "business",
    # weekly, Friday (3)
    "weekly": "weekly", "week": "weekly", "w": "weekly",
    # twice a month (4)
    "semimonthly": "semimonthly", "twicemonthly": "semimonthly", "halfmonthly": "semimonthly",
    # monthly (5)
    "monthly": "monthly", "month": "monthly", "m": "monthly",
    # quarterly (6)
    "quarterly": "quarterly", "quarter": "quarterly", "q": "quarterly",
    # twice a year (7)
    "semiannually": "semiannually", "semiannual": "semiannually", "halfyearly": "semiannually",
    "halfyear": "semiannually", "biannual": "semiannually", "biannually": "semiannually",
    # yearly (8)
    "annually": "annually", "annual": "annually", "yearly": "annually", "year": "annually",
    "a": "annually", "y": "annually",
}


def normalize_frequency(frequency: Union[str, int, None]) -> Optional[str]:
    """Return the canonical frequency name for a name, alias or EVDS code (1-8).

    None stays None (the series' own frequency is used).
    Raises ValueError for anything unknown, instead of silently falling back to daily data.
    """
    if frequency is None:
        return None
    if isinstance(frequency, Frequency):
        frequency = frequency.value
    if isinstance(frequency, bool):
        raise ValueError(f"Invalid frequency: {frequency!r}")
    if isinstance(frequency, int):
        if 1 <= frequency <= len(FREQUENCY_NAMES):
            return FREQUENCY_NAMES[frequency - 1]
        raise ValueError(
            f"Invalid frequency code {frequency!r}. EVDS frequency codes are 1-8: "
            + ", ".join(f"{i}={name}" for i, name in enumerate(FREQUENCY_NAMES, 1))
        )
    if isinstance(frequency, str):
        key = frequency.strip().lower()
        if key.isdigit():
            return normalize_frequency(int(key))
        for ch in (" ", "-", "_"):
            key = key.replace(ch, "")
        if key in FREQUENCY_ALIASES:
            return FREQUENCY_ALIASES[key]
    raise ValueError(
        f"Unknown frequency {frequency!r}. Use one of: {', '.join(FREQUENCY_NAMES)} "
        f"(aliases such as 'yearly', 'quarter', 'month', 'week', 'day' and codes 1-8 also work)."
    )


def freq_enum(frequency: Union[str, int]) -> str:
    name = normalize_frequency(frequency)
    return f"&frequency={FREQUENCY_NAMES.index(name) + 1}"


def correct_types(value: Optional[tuple], enum_class) -> Union[str, int, tuple]:
    if value is None:
        return value
    # first_type = type(next(iter(enum_class)).value)
    if isinstance(value, tuple):
        return tuple(map(lambda x: correct_types(x, enum_class), value))
    if isinstance(value, enum_class):
        return value.value
    if isinstance(value, str) and hasattr(enum_class, "from_str"):
        return enum_class.from_str(value).value
    else:
        return value
