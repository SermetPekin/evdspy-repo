"""Shared logic for the evdspy Streamlit app.

Pure helpers (no ``st.*``) are kept separate from the cached loaders so they
can be unit-tested with plain pytest.
"""
from __future__ import annotations

import datetime as dt
import io
from typing import Optional, Sequence

import pandas as pd
import streamlit as st

from evdspy.EVDSlocal.index_requests.catalog import (
    get_categories,
    get_datagroups,
    search_datagroups,
    search_series,
)
from evdspy.EVDSlocal.index_requests.get_series_indexes_exp import get_series_exp

# --------------------------------------------------------------------------- options
FREQUENCIES: dict[str, Optional[str]] = {
    "Native": None,
    "Daily": "daily",
    "Business days": "business",
    "Weekly": "weekly",
    "Semimonthly": "semimonthly",
    "Monthly": "monthly",
    "Quarterly": "quarterly",
    "Semiannually": "semiannually",
    "Annually": "annually",
}

AGGREGATIONS: dict[str, Optional[str]] = {
    "Series default": None,
    "Average": "avg",
    "Minimum": "min",
    "Maximum": "max",
    "First": "first",
    "Last": "last",
    "Sum": "sum",
}

FORMULAS: dict[str, Optional[str]] = {
    "Level": None,
    "Percentage change": "percentage_change",
    "Difference": "difference",
    "Year-over-year % change": "yoy",
    "Year-over-year difference": "yoy_diff",
    "Moving average": "moving_average",
    "Moving sum": "moving_sum",
}

SERIES_COLUMNS = (
    "SERIE_CODE",
    "SERIE_NAME_ENG",
    "SERIE_NAME",
    "DATAGROUP_CODE",
    "FREQUENCY_STR",
    "START_DATE",
    "END_DATE",
)

DATAGROUP_COLUMNS = (
    "DATAGROUP_CODE",
    "DATAGROUP_NAME_ENG",
    "DATAGROUP_NAME",
    "FREQUENCY_STR",
    "START_DATE",
    "END_DATE",
    "LAST_UPDATED",
)

DATE_COLUMN = "Tarih"
# Key of the fetched table that combines every individual series.
SERIES_TABLE = "series"

NAME_COLUMNS = ("SERIE_NAME_ENG", "SERIE_NAME", "DATAGROUP_NAME_ENG", "DATAGROUP_NAME")

# EVDS reports frequencies in Turkish; show English labels in the app.
FREQUENCY_LABELS = {
    "GÜNLÜK": "Daily",
    "İŞ GÜNÜ": "Business days",
    "HAFTALIK(CUMA)": "Weekly (Fri)",
    "HAFTALIK(ÇARŞAMBA)": "Weekly (Wed)",
    "AYDA İKİ KEZ": "Semimonthly",
    "AYLIK": "Monthly",
    "ÜÇ AYLIK": "Quarterly",
    "ALTI AYLIK": "Semiannual",
    "YILLIK": "Annual",
}


# --------------------------------------------------------------------------- pure helpers
def pick_columns(df: pd.DataFrame, columns: Sequence[str]) -> pd.DataFrame:
    """Return ``df`` restricted to the known ``columns`` that exist, in order."""
    present = [c for c in columns if c in df.columns]
    out = df[present].reset_index(drop=True) if present else df.reset_index(drop=True)
    if "FREQUENCY_STR" in out.columns:
        out["FREQUENCY_STR"] = out["FREQUENCY_STR"].map(english_frequency)
    for col in NAME_COLUMNS:
        if col in out.columns:
            out[col] = out[col].map(clean_text)
    return out


def table_columns(code_column: str) -> dict:
    """Readable ``st.dataframe`` column config shared by series and datagroup tables."""
    return {
        "In basket": st.column_config.CheckboxColumn("In basket", width="small", pinned=True),
        code_column: st.column_config.TextColumn("Code", width=150, pinned=True),
        "SERIE_NAME_ENG": st.column_config.TextColumn("Name", width="large"),
        "SERIE_NAME": st.column_config.TextColumn("Name (TR)", width="medium"),
        "DATAGROUP_NAME_ENG": st.column_config.TextColumn("Name", width="large"),
        "DATAGROUP_NAME": st.column_config.TextColumn("Name (TR)", width="medium"),
        **({"DATAGROUP_CODE": st.column_config.TextColumn("Datagroup")} if code_column != "DATAGROUP_CODE" else {}),
        "FREQUENCY_STR": st.column_config.TextColumn("Frequency"),
        "START_DATE": st.column_config.TextColumn("Start"),
        "END_DATE": st.column_config.TextColumn("End"),
        "LAST_UPDATED": st.column_config.TextColumn("Updated"),
    }


def english_frequency(value) -> str:
    text = " ".join(str(value).split()) if isinstance(value, str) else ""
    return FREQUENCY_LABELS.get(text, text)


def category_options(categories: pd.DataFrame) -> list[tuple[str, str]]:
    """Return ``(category_id, label)`` pairs, indenting subcategories by level."""
    out: list[tuple[str, str]] = []
    for _, row in categories.iterrows():
        raw_id = row.get("CATEGORY_ID", "")
        if isinstance(raw_id, float) and raw_id.is_integer():
            raw_id = int(raw_id)
        cat_id = str(raw_id)
        title = str(row.get("TOPIC_TITLE_ENG") or row.get("TOPIC_TITLE_TR") or cat_id)
        title = " ".join(title.split())
        try:
            level = max(int(row.get("SEVIYE", 1)) - 1, 0)
        except (TypeError, ValueError):
            level = 0
        out.append((cat_id, f"{'· ' * level}{title} ({cat_id})"))
    return out


def clean_text(value) -> str:
    """Collapse the repeated whitespace EVDS puts in names (``'US  Dollar'``)."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    return " ".join(str(value).split())


def basket_items(df: pd.DataFrame) -> dict[str, dict[str, str]]:
    """``{code: {"name", "datagroup"}}`` for every row of a series table."""
    if df.empty:
        return {}

    def column(name: str) -> list[str]:
        if name not in df.columns:
            return [""] * len(df)
        return [clean_text(v) for v in df[name]]

    items: dict[str, dict[str, str]] = {}
    for code, eng, tr, group in zip(
        column("SERIE_CODE"), column("SERIE_NAME_ENG"), column("SERIE_NAME"), column("DATAGROUP_CODE")
    ):
        if code:
            items[code] = {"name": eng or tr, "datagroup": group}
    return items


def add_to_basket(basket: dict, items: dict) -> tuple[dict, int]:
    """Return ``basket`` with new ``items`` appended (order kept) and how many were new."""
    result = dict(basket)
    added = 0
    for code, item in items.items():
        code = code.strip()
        if code and code not in result:
            result[code] = item
            added += 1
    return result, added


def remove_at(basket: dict, row: int) -> dict:
    """Return ``basket`` without the item at position ``row`` (ignored if out of range)."""
    codes = list(basket)
    if not 0 <= row < len(codes):
        return dict(basket)
    return {c: v for c, v in basket.items() if c != codes[row]}


def datagroup_items(df: pd.DataFrame) -> dict[str, dict[str, str]]:
    """``{datagroup code: {"name", "datagroup": ""}}`` for rows of a datagroup table."""
    items: dict[str, dict[str, str]] = {}
    for _, row in df.iterrows():
        code = clean_text(row.get("DATAGROUP_CODE"))
        if code:
            name = clean_text(row.get("DATAGROUP_NAME_ENG")) or clean_text(row.get("DATAGROUP_NAME"))
            items[code] = {"name": name, "datagroup": ""}
    return items


def basket_counts(basket: dict) -> tuple[int, int]:
    """Return ``(series, datagroups)`` in the basket."""
    groups = sum(is_datagroup_code(c) for c in basket)
    return len(basket) - groups, groups


def basket_summary(basket: dict) -> str:
    """Human label such as ``"3 series · 1 datagroup"``."""
    n_series, n_groups = basket_counts(basket)
    parts = []
    if n_series:
        parts.append(f"{n_series} series")
    if n_groups:
        parts.append(f"{n_groups} datagroup{'s' if n_groups != 1 else ''}")
    return " · ".join(parts) or "nothing"


def basket_frame(basket: dict[str, dict[str, str]]) -> pd.DataFrame:
    """Table shown in the sidebar: one row per basket item with a remove button."""
    return pd.DataFrame(
        {
            "Item": [item.get("name") or code for code, item in basket.items()],
            "Code": list(basket),
            "Type": [["Datagroup" if is_datagroup_code(c) else "Series"] for c in basket],
            "Remove": [":material/close:"] * len(basket),
        }
    )


def mark_in_basket(df: pd.DataFrame, basket: dict, code_col: str = "SERIE_CODE") -> pd.DataFrame:
    """Prepend an ``In basket`` flag column to a series or datagroup table."""
    flagged = df.copy()
    flagged.insert(0, "In basket", [clean_text(c) in basket for c in flagged[code_col]])
    return flagged


def datagroup_list_snippet(items: dict[str, dict[str, str]]) -> str:
    """Python list of datagroup codes with their names as comments."""
    lines = ["datagroups = ["]
    lines += [f"    {code!r},  # {item.get('name', '')}".rstrip(" #") for code, item in items.items()]
    lines += ["]", "", "# Fetch one whole table, e.g.:", "# from evdspy import get_series_exp"]
    first = next(iter(items), "bie_...")
    lines.append(f"# df = get_series_exp({first!r}, start_date='2024-01-01').data")
    return "\n".join(lines) + "\n"


def format_date(value: dt.date) -> str:
    """Format a date the way EVDS expects (``dd-mm-YYYY``)."""
    return value.strftime("%d-%m-%Y")


# EVDS returns a whole datagroup in one request. Above this many series from one
# datagroup, fetching the datagroup and dropping unwanted columns is cheaper.
DATAGROUP_FETCH_THRESHOLD = 10


def is_datagroup_code(code: str) -> bool:
    return code.strip().lower().startswith("bie_")


def plan_fetch(
    codes: Sequence[str],
    datagroups: Sequence[str],
    aggregation: Optional[str] = None,
    formulas: Optional[str] = None,
    threshold: int = DATAGROUP_FETCH_THRESHOLD,
) -> tuple[dict[str, list[str]], list[str]]:
    """Split ``codes`` into whole-datagroup requests and individual series.

    ``datagroups[i]`` is the datagroup of ``codes[i]`` ("" when unknown). Returns
    ``({datagroup: [codes kept from it]}, [codes fetched one by one])``.
    EVDS rejects aggregation and formulas on datagroup requests, so with either
    set every code is fetched individually.
    """
    groups: dict[str, list[str]] = {}
    for code, dg in zip(codes, datagroups):
        if dg and not is_datagroup_code(code):
            groups.setdefault(dg, []).append(code)
    whole: dict[str, list[str]] = {}
    if not aggregation and not formulas:
        whole = {dg: members for dg, members in groups.items() if len(members) > threshold}
    via_group = {c for members in whole.values() for c in members}
    return whole, [c for c in codes if c not in via_group]


def build_snippet(
    codes: Sequence[str],
    start: dt.date,
    end: dt.date,
    frequency: Optional[str] = None,
    aggregation: Optional[str] = None,
    formulas: Optional[str] = None,
    whole: Optional[dict[str, list[str]]] = None,
) -> str:
    """Return Python code that reproduces the current fetch with evdspy."""
    options = [f"start_date={format_date(start)!r}", f"end_date={format_date(end)!r}"]
    if frequency:
        options.append(f"frequency={frequency!r}")
    if aggregation:
        options.append(f"aggregation={aggregation!r}")
    if formulas:
        options.append(f"formulas={formulas!r}")

    def as_list(items: Sequence[str], indent: str) -> str:
        if len(items) == 1:
            return repr(items[0])
        inner = f",\n{indent}    ".join(repr(c) for c in items)
        return f"[\n{indent}    {inner},\n{indent}]"

    if not whole:
        body = ",\n".join([f"    {as_list(codes, '    ')}", *(f"    {o}" for o in options)])
        return (
            "from evdspy import get_series_exp\n\n"
            f"result = get_series_exp(\n{body},\n)\n"
            "df = result.data\n"
            "metadata = result.metadata\n"
        )

    via_group = {c for members in whole.values() for c in members}
    singles = [c for c in codes if c not in via_group]
    lines = [
        "from evdspy import get_series_exp",
        "",
        f"options = dict({', '.join(options)})",
        "parts = []",
    ]
    for dg, members in whole.items():
        lines += [
            "",
            f"# {len(members)} series from {dg}: one request for the whole datagroup,",
            "# then keep only the series you need.",
            f"group = get_series_exp({dg!r}, **options).data",
            f"parts.append(group[['Tarih', *{as_list(members, '')}]])",
        ]
    if singles:
        lines += [
            "",
            f"parts.append(get_series_exp({as_list(singles, '')}, **options).data)",
        ]
    lines += [
        "",
        "df = parts[0]",
        "for part in parts[1:]:",
        "    df = df.merge(part, on='Tarih', how='outer')",
    ]
    return "\n".join(lines) + "\n"


def value_columns(df: pd.DataFrame) -> list[str]:
    """Numeric series columns in a ``get_series_exp`` result (excludes the date)."""
    return [
        c
        for c in df.columns
        if c != DATE_COLUMN and pd.api.types.is_numeric_dtype(df[c])
    ]


def chart_spec(df: pd.DataFrame, columns: Optional[Sequence[str]] = None) -> dict:
    """ECharts option for a time-series line chart of ``columns`` (default: all numeric)."""
    cols = list(columns) if columns is not None else value_columns(df)
    return {
        "legend": {"type": "scroll"},
        "tooltip": {"trigger": "axis"},
        "dataset": {"source": df[[DATE_COLUMN, *cols]]},
        "xAxis": {"type": "time"},
        "yAxis": {"scale": True},
        "dataZoom": [{"type": "inside"}, {"type": "slider"}],
        "series": [
            {
                "type": "line",
                "name": col,
                "showSymbol": False,
                "connectNulls": True,
                "encode": {"x": DATE_COLUMN, "y": col},
            }
            for col in cols
        ],
    }


def sheet_name(table: dict) -> str:
    """Excel sheet name for a fetched table (max 31 characters)."""
    return ("series" if table["key"] == SERIES_TABLE else table["key"])[:31]


def to_excel_bytes(tables: Sequence[dict]) -> bytes:
    """Workbook with one sheet per fetched table plus a combined ``metadata`` sheet."""
    buffer = io.BytesIO()
    metas = []
    # pandas-stubs rejects BytesIO here, but pandas documents it as supported.
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:  # ty: ignore[invalid-argument-type]
        for table in tables:
            table["data"].to_excel(writer, sheet_name=sheet_name(table), index=False)
            meta = table["metadata"]
            if isinstance(meta, pd.DataFrame) and not meta.empty:
                metas.append(meta.assign(TABLE=sheet_name(table)))
        if metas:
            pd.concat(metas, ignore_index=True).to_excel(writer, sheet_name="metadata", index=False)
    return buffer.getvalue()


# --------------------------------------------------------------------------- API key
def configured_api_key() -> Optional[str]:
    """API key from the environment / .env / saved key, or ``None``."""
    from evdspy.EVDSlocal.index_requests.user_requests.Api_requester import (
        _resolve_api_key_lazily,
    )

    key = _resolve_api_key_lazily(check=False)
    return key if isinstance(key, str) and key else None


def session_api_key() -> Optional[str]:
    """Key entered on the Settings page for this browser session only."""
    key = st.session_state.get("session_api_key") or ""
    return key.strip() or None


def obscure_key(key: str) -> str:
    """Show only the first and last two characters of a key."""
    key = key.strip()
    return f"{key[:2]}{'•' * max(len(key) - 4, 4)}{key[-2:]}" if len(key) > 4 else "••••"


def key_works(key: str) -> bool:
    """Make one uncached catalog request to confirm EVDS accepts ``key``."""
    from evdspy.EVDSlocal.messages.error_classes import EvdsAuthError

    try:
        get_categories(api_key=key, cache=False)
    except EvdsAuthError:
        return False
    return True


def _write_key_to_dotenv(api_key: str):
    """Write or update EVDS_API_KEY in ./.env while preserving other lines."""
    from pathlib import Path

    env_path = Path(".") / ".env"
    new_line = f"EVDS_API_KEY={api_key}"
    if env_path.is_file():
        lines = env_path.read_text(encoding="utf-8").splitlines()
        replaced = False
        updated = []
        for line in lines:
            if line.strip().startswith("EVDS_API_KEY="):
                updated.append(new_line)
                replaced = True
            else:
                updated.append(line)
        if not replaced:
            updated.append(new_line)
        env_path.write_text("\n".join(updated) + "\n", encoding="utf-8")
    else:
        env_path.write_text(new_line + "\n", encoding="utf-8")
    return env_path


def save_key_to_dotenv(key: str) -> str:
    """Write ``EVDS_API_KEY`` to ``./.env`` and activate it for this process."""
    import os

    from evdspy.EVDSlocal.config.apikey_class import ApikeyClass

    key = key.strip()
    target = _write_key_to_dotenv(key)
    os.environ["EVDS_API_KEY"] = key
    ApikeyClass().set_api_key_runtime(value=key)
    return str(target)


# --------------------------------------------------------------------------- cache
def cache_folder():
    from pathlib import Path

    return Path.home() / ".cache" / "evdspy"


def cache_stats() -> tuple[int, int]:
    """Return ``(file_count, total_bytes)`` of the evdspy on-disk cache."""
    folder = cache_folder()
    if not folder.is_dir():
        return 0, 0
    files = [p for p in folder.rglob("*") if p.is_file()]
    return len(files), sum(p.stat().st_size for p in files)


def human_size(num_bytes: int) -> str:
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


# --------------------------------------------------------------------------- cached loaders
# The ``_api_key`` argument is excluded from cache hashing: catalog data does
# not depend on who requested it, and the key should not influence cache keys.
@st.cache_data(ttl="1h", show_spinner="Loading EVDS categories...")
def load_categories(_api_key: Optional[str]) -> pd.DataFrame:
    return get_categories(api_key=_api_key, cache=True)


@st.cache_data(ttl="1h", max_entries=200, show_spinner="Loading datagroups...")
def load_datagroups(category_id: str, _api_key: Optional[str]) -> pd.DataFrame:
    return pick_columns(
        get_datagroups(category_id=category_id, api_key=_api_key, cache=True),
        DATAGROUP_COLUMNS,
    )


@st.cache_data(ttl="1h", max_entries=200, show_spinner="Loading series list...")
def load_series_list(datagroup: str, _api_key: Optional[str]) -> pd.DataFrame:
    return pick_columns(
        search_series("", datagroup=datagroup, api_key=_api_key, cache=True),
        SERIES_COLUMNS,
    )


@st.cache_data(ttl="1h", show_spinner="Loading the datagroup catalog...")
def load_all_datagroups(_api_key: Optional[str]) -> pd.DataFrame:
    return pick_columns(get_datagroups(api_key=_api_key, cache=True), DATAGROUP_COLUMNS)


@st.cache_data(ttl="1h", max_entries=200, show_spinner="Searching datagroups...")
def run_datagroup_search(query: str, _api_key: Optional[str]) -> pd.DataFrame:
    df = search_datagroups(query, api_key=_api_key, cache=True)
    return pick_columns(df, DATAGROUP_COLUMNS) if not df.empty else df


@st.cache_data(ttl="1h", max_entries=200, show_spinner="Searching EVDS...")
def run_search(
    query: str, datagroup: Optional[str], _api_key: Optional[str]
) -> pd.DataFrame:
    df = search_series(query, datagroup=datagroup, api_key=_api_key, cache=True)
    return pick_columns(df, SERIES_COLUMNS) if not df.empty else df


def _merge_on_date(parts: list[pd.DataFrame], order: Sequence[str]) -> pd.DataFrame:
    merged = parts[0]
    for part in parts[1:]:
        new_cols = [c for c in part.columns if c == DATE_COLUMN or c not in merged.columns]
        merged = merged.merge(part[new_cols], on=DATE_COLUMN, how="outer")
    merged = merged.sort_values(DATE_COLUMN).reset_index(drop=True)
    ordered = [c for c in order if c in merged.columns]
    rest = [c for c in merged.columns if c != DATE_COLUMN and c not in ordered]
    return merged[[DATE_COLUMN, *ordered, *rest]]


def _metadata_codes(meta: pd.DataFrame) -> Optional[pd.Series]:
    for col in ("SERIE.CODE", "SERIE_CODE"):
        if isinstance(meta, pd.DataFrame) and col in meta.columns:
            return meta[col].astype(str)
    return None


def fetch_series(
    codes: tuple[str, ...],
    datagroups: tuple[str, ...],
    start: dt.date,
    end: dt.date,
    frequency: Optional[str],
    aggregation: Optional[str],
    formulas: Optional[str],
    _api_key: Optional[str],
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, list[str]]]:
    """Fetch ``codes``; large same-datagroup sets come from one datagroup request.

    Returns ``(data, metadata, whole)`` where ``whole`` maps each datagroup that
    was downloaded in one request to the series kept from it.
    """

    def request(index):
        return get_series_exp(
            index,
            start_date=format_date(start),
            end_date=format_date(end),
            frequency=frequency,
            aggregation=aggregation,
            formulas=formulas,
            cache=True,
            meta_cache=True,
            api_key=_api_key,
        )

    whole, singles = plan_fetch(codes, datagroups, aggregation, formulas)
    parts: list[pd.DataFrame] = []
    metas: list[pd.DataFrame] = []

    for dg, members in list(whole.items()):
        result = request(dg)
        present = [c for c in members if c in result.data.columns]
        missing = [c for c in members if c not in present]
        if missing:  # not in the datagroup table: fetch them individually instead
            singles += missing
            whole[dg] = present
        if present:
            parts.append(result.data[[DATE_COLUMN, *present]])
            meta_codes = _metadata_codes(result.metadata)
            if meta_codes is not None:
                metas.append(result.metadata[meta_codes.isin(present).to_numpy()])
    whole = {dg: m for dg, m in whole.items() if m}

    if singles:
        result = request(list(singles))
        parts.append(result.data)
        if isinstance(result.metadata, pd.DataFrame):
            metas.append(result.metadata)

    data = _merge_on_date(parts, codes)
    metadata = pd.concat(metas, ignore_index=True) if metas else pd.DataFrame()
    return data, metadata, whole



@st.cache_data(ttl="15m", max_entries=100, show_spinner="Fetching data from EVDS...")
def fetch_tables(
    codes: tuple[str, ...],
    datagroups: tuple[str, ...],
    start: dt.date,
    end: dt.date,
    frequency: Optional[str],
    aggregation: Optional[str],
    formulas: Optional[str],
    _api_key: Optional[str],
) -> list[dict]:
    """Fetch the basket as tables: all series combined, plus one per datagroup code.

    Datagroups stay separate because their dates and frequency can differ from the
    other series. EVDS rejects aggregation and formulas on datagroup requests, so
    datagroup tables use the frequency only (``options_dropped`` flags this).
    """
    tables: list[dict] = []
    series = [(c, d) for c, d in zip(codes, datagroups) if not is_datagroup_code(c)]
    if series:
        data, metadata, whole = fetch_series(
            tuple(c for c, _ in series),
            tuple(d for _, d in series),
            start,
            end,
            frequency,
            aggregation,
            formulas,
            _api_key,
        )
        tables.append(
            dict(
                key=SERIES_TABLE,
                codes=[c for c, _ in series],
                data=data,
                metadata=metadata,
                whole=whole,
                options_dropped=False,
            )
        )
    for code in codes:
        if not is_datagroup_code(code):
            continue
        result = get_series_exp(
            code,
            start_date=format_date(start),
            end_date=format_date(end),
            frequency=frequency,
            cache=True,
            meta_cache=True,
            api_key=_api_key,
        )
        tables.append(
            dict(
                key=code,
                codes=[code],
                data=result.data,
                metadata=result.metadata if isinstance(result.metadata, pd.DataFrame) else pd.DataFrame(),
                whole={},
                options_dropped=bool(aggregation or formulas),
            )
        )
    return tables
