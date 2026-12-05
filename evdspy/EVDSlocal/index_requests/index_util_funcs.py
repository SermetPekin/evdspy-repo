import pandas as pd
import typing as t
from ..common.colors import print_with_failure_style
from ..components.excel_class import correct_folder
from .get_series_indexes_utils import parse_evds_dates


def try_date(df: pd.DataFrame, frequency=None):
    """Normalize the DataFrame's date index into period-start Timestamps.

    Always preserves ``df.index.name`` (e.g. ``'Tarih'``) across all
    frequencies and aggregations so resetting the index never produces an
    ``'index'`` column.
    """
    if df.index.name is None:
        return df
    df = df.copy()
    index_name = df.index.name
    parsed = parse_evds_dates(df.index, name=index_name)
    if not parsed.isna().all():
        df.index = parsed
    return df


def make_date_first_column_helper(df, col_name):
    if col_name not in df.columns:
        return df
    cols = [col_name] + [col for col in df if col != col_name]
    df = df[cols]
    return df


def make_date_first_column(df):
    col_names = (
        "YEARWEEK",
        "Tarih",
    )
    for col_name in col_names:
        df = make_date_first_column_helper(df, col_name)
    return df


def drop_unix(df):
    UnixTime = "UNIXTIME"
    if UnixTime in df.columns:
        df = df.drop(columns=[UnixTime])
    return df


def json_to_df(json_content: t.Union[list, dict]):
    if isinstance(json_content, dict):
        if "items" not in json_content:
            raise ValueError("EVDS JSON response object does not contain 'items'.")
        json_content = json_content["items"]
    df = pd.DataFrame.from_records(json_content)
    df = drop_unix(df)
    df = make_date_first_column(df)
    return df


def make_df_float(df):
    def check_cols(x: str):
        items = (
            "Tarih" not in x,
            "WEEK" not in x,
            "DAY" not in x,
            "YEAR" not in x,
        )
        return all(items)

    # Preserve metadata DataFrames (which have no 'Tarih' column) as-is.
    if "Tarih" not in df.columns:
        return df

    df = df.copy()
    for col in df.columns:
        if not check_cols(str(col)):
            continue
        series = df[col].mask(df[col] == "")
        try:
            df[col] = pd.to_numeric(series, errors="raise").astype(float)
        except (ValueError, TypeError):
            pass
    return df


def json_to_excel(json_content: list, file_name, try_float=True):
    file_name = correct_folder(file_name, "xlsx")
    df = json_to_df(json_content)
    if try_float:
        df = make_df_float(df)
    try:
        df = make_date_first_column(df)
        df.to_excel(file_name)
    except Exception:
        print(f"could not write excel file {file_name}. =>file is probably open")
