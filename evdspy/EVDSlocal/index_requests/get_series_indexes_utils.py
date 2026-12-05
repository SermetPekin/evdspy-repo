from datetime import date, datetime
from enum import Enum
import os
import re
from typing import Any, Optional, Union

import pandas as pd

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


DateLike = Union[str, date, datetime, pd.Timestamp]

_ISO_DATE_RE = re.compile(r"^(\d{4})[-/](\d{1,2})[-/](\d{1,2})(?:[T\s].*)?$")
_DMY_DATE_RE = re.compile(r"^(\d{1,2})[-/](\d{1,2})[-/](\d{4})$")
_YEAR_RE = re.compile(r"^(\d{4})$")
_YM_RE = re.compile(r"^(\d{4})-(\d{1,2})$")
_QUARTER_RE = re.compile(r"^(\d{4})-?[Qq]([1-4])$")
_SEMIANNUAL_RE = re.compile(r"^(\d{4})-?[SsHh]([1-2])$")


def normalize_date(value: DateLike) -> str:
    """Normalize a date input to EVDS's ``DD-MM-YYYY`` string format.

    Accepts:
      - ``datetime.date``, ``datetime.datetime``, ``pandas.Timestamp``
      - ISO ``'YYYY-MM-DD'`` (and ISO datetime strings)
      - ``'DD-MM-YYYY'`` (EVDS native format)

    Raises ``ValueError`` for invalid or unrecognized date inputs.
    """
    if isinstance(value, bool) or value is None:
        raise ValueError(
            f"Invalid date {value!r}. Expected 'DD-MM-YYYY', 'YYYY-MM-DD', or datetime.date."
        )
    if isinstance(value, pd.Timestamp):
        if pd.isna(value):
            raise ValueError("Invalid date: NaT.")
        return value.strftime("%d-%m-%Y")
    if isinstance(value, (datetime, date)):
        return value.strftime("%d-%m-%Y")
    if isinstance(value, str):
        text = value.strip()
        m = _ISO_DATE_RE.match(text)
        if m:
            y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
            return date(y, mo, d).strftime("%d-%m-%Y")
        m = _DMY_DATE_RE.match(text)
        if m:
            d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
            return date(y, mo, d).strftime("%d-%m-%Y")
    raise ValueError(
        f"Invalid date {value!r}. Expected 'DD-MM-YYYY', ISO 'YYYY-MM-DD', or datetime.date."
    )


def parse_evds_date(value: Any) -> pd.Timestamp:
    """Parse any EVDS period label into a period-start ``pd.Timestamp``.

    Handles daily/weekly/semimonthly (``'31-12-2024'``), ISO (``'2024-12-31'``),
    monthly (``'2024-01'``), quarterly (``'2024-Q1'``), semiannual (``'2024-S1'``),
    and annual (``2024`` / ``'2024'``) representations.
    """
    if value is None or isinstance(value, bool):
        return pd.NaT
    if isinstance(value, pd.Timestamp):
        return value
    if isinstance(value, (datetime, date)):
        return pd.Timestamp(value)
    if isinstance(value, (int, float)):
        if pd.isna(value):
            return pd.NaT
        iv = int(value)
        if iv == value and 1000 <= iv <= 9999:
            return pd.Timestamp(year=iv, month=1, day=1)
        return pd.NaT

    text = str(value).strip()
    if not text:
        return pd.NaT

    try:
        m = _DMY_DATE_RE.match(text)
        if m:
            d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
            return pd.Timestamp(year=y, month=mo, day=d)

        m = _ISO_DATE_RE.match(text)
        if m:
            y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
            return pd.Timestamp(year=y, month=mo, day=d)

        m = _YM_RE.match(text)
        if m:
            y, mo = int(m.group(1)), int(m.group(2))
            return pd.Timestamp(year=y, month=mo, day=1)

        m = _QUARTER_RE.match(text)
        if m:
            y, q = int(m.group(1)), int(m.group(2))
            return pd.Timestamp(year=y, month=3 * (q - 1) + 1, day=1)

        m = _SEMIANNUAL_RE.match(text)
        if m:
            y, h = int(m.group(1)), int(m.group(2))
            return pd.Timestamp(year=y, month=1 if h == 1 else 7, day=1)

        m = _YEAR_RE.match(text)
        if m:
            y = int(m.group(1))
            return pd.Timestamp(year=y, month=1, day=1)

        return pd.to_datetime(text, errors="coerce")
    except (ValueError, TypeError):
        return pd.NaT


def parse_evds_dates(values: Any, name: Optional[str] = "Tarih") -> pd.DatetimeIndex:
    """Parse a sequence/Index/Series of EVDS period labels into a DatetimeIndex."""
    if isinstance(values, pd.DatetimeIndex):
        return values.rename(name)
    return pd.DatetimeIndex([parse_evds_date(v) for v in values], name=name)


def align_date_to_frequency_start(
    value: DateLike, frequency: Union[str, int, None]
) -> str:
    """Snap a date to the first day of its EVDS period for low-frequency queries.

    EVDS3 silently drops the first period when ``startDate`` is not the first
    day of the requested frequency (e.g. ``02-01-2024`` with ``annually`` drops
    all of 2024). This snaps ``monthly``, ``quarterly``, ``semiannually``, and
    ``annually`` dates to their period start; higher frequencies stay unchanged.
    """
    dmy = normalize_date(value)
    canonical = normalize_frequency(frequency)
    if canonical not in ("monthly", "quarterly", "semiannually", "annually"):
        return dmy

    dt = datetime.strptime(dmy, "%d-%m-%Y").date()
    if canonical == "monthly":
        aligned = date(dt.year, dt.month, 1)
    elif canonical == "quarterly":
        q_start_month = ((dt.month - 1) // 3) * 3 + 1
        aligned = date(dt.year, q_start_month, 1)
    elif canonical == "semiannually":
        h_start_month = 1 if dt.month <= 6 else 7
        aligned = date(dt.year, h_start_month, 1)
    else:  # annually
        aligned = date(dt.year, 1, 1)
    return aligned.strftime("%d-%m-%Y")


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
        return str(self.value)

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
        return str(self.value)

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


AGGREGATION_NAMES = ("avg", "min", "max", "first", "last", "sum")

AGGREGATION_ALIASES = {
    "avg": "avg",
    "average": "avg",
    "mean": "avg",
    "min": "min",
    "minimum": "min",
    "max": "max",
    "maximum": "max",
    "first": "first",
    "start": "first",
    "open": "first",
    "last": "last",
    "end": "last",
    "close": "last",
    "sum": "sum",
    "total": "sum",
}

FORMULA_ALIASES = {
    "level": 0,
    "raw": 0,
    "percentagechange": 1,
    "percentchange": 1,
    "pctchange": 1,
    "pct": 1,
    "mom": 1,
    "difference": 2,
    "diff": 2,
    "yeartoyearpercentchange": 3,
    "yeartoyearpercentagechange": 3,
    "yoy": 3,
    "yoypct": 3,
    "yoypercent": 3,
    "annualpct": 3,
    "yeartoyear": 3,
    "yeartoyeardifferences": 4,
    "yeartoyeardifference": 4,
    "yoydiff": 4,
    "percentagechangecompared": 5,
    "ytdpct": 5,
    "pctvsprevyearend": 5,
    "differencecompared": 6,
    "ytddiff": 6,
    "diffvsprevyearend": 6,
    "movingaverage": 7,
    "ma": 7,
    "mavg": 7,
    "movingsum": 8,
    "msum": 8,
}


def normalize_aggregation(aggregation: Union[str, AggregationType, None]) -> Optional[str]:
    """Return the canonical EVDS aggregation name, accepting common aliases.

    None stays None. Raises ValueError for unknown values instead of letting
    typos (e.g. 'median') reach EVDS unchecked.
    """
    if aggregation is None:
        return None
    if isinstance(aggregation, AggregationType):
        return aggregation.value
    if isinstance(aggregation, str):
        key = aggregation.strip().lower()
        for ch in (" ", "-", "_"):
            key = key.replace(ch, "")
        if key in AGGREGATION_ALIASES:
            return AGGREGATION_ALIASES[key]
    raise ValueError(
        f"Unknown aggregation {aggregation!r}. Use one of: {', '.join(AGGREGATION_NAMES)} "
        f"(aliases such as 'mean', 'average', 'total', 'start', 'end' also work)."
    )


def normalize_formula(formula: Union[str, int, Formulas, None]) -> Optional[int]:
    """Return the canonical EVDS formula code (0-8) for a name, alias, or code.

    None stays None. Raises ValueError for unknown names or out-of-range codes.
    """
    if formula is None:
        return None
    if isinstance(formula, Formulas):
        return formula.value
    if isinstance(formula, bool):
        raise ValueError(f"Invalid formula: {formula!r}")
    if isinstance(formula, int):
        if 0 <= formula <= 8:
            return formula
        raise ValueError(
            f"Invalid formula code {formula!r}. EVDS formula codes are 0-8."
        )
    if isinstance(formula, str):
        key = formula.strip().lower()
        if key.isdigit():
            return normalize_formula(int(key))
        for ch in (" ", "-", "_"):
            key = key.replace(ch, "")
        if key in FORMULA_ALIASES:
            return FORMULA_ALIASES[key]
    raise ValueError(
        f"Unknown formula {formula!r}. Use a code 0-8 or a name/alias such as "
        f"'level', 'percentage_change' ('pct'), 'difference' ('diff'), "
        f"'year_to_year_percent_change' ('yoy'), 'year_to_year_differences' ('yoy_diff'), "
        f"'moving_average' ('ma'), 'moving_sum'."
    )


def correct_types(value: Optional[tuple], enum_class) -> Union[str, int, tuple]:
    if value is None:
        return value
    if isinstance(value, (tuple, list)):
        return tuple(correct_types(x, enum_class) for x in value)
    if enum_class is Formulas:
        return normalize_formula(value)
    if enum_class is AggregationType:
        return normalize_aggregation(value)
    if isinstance(value, enum_class):
        return value.value
    if isinstance(value, str) and hasattr(enum_class, "from_str"):
        return enum_class.from_str(value).value
    return value
