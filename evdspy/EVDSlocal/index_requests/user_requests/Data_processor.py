# ....................................................................... DataProcessor
from typing import TYPE_CHECKING, Any, Optional

import pandas as pd

from evdspy.EVDSlocal.index_requests.index_util_funcs import make_df_float, json_to_df
from evdspy.EVDSlocal.index_requests.index_util_funcs import try_date
from evdspy.EVDSlocal.messages.error_classes import EvdsEmptyDataError, EvdsRequestError

if TYPE_CHECKING:
    from evdspy.EVDSlocal.index_requests.user_requests import RequestConfig


class DataProcessor:
    def __init__(
        self,
        data: Any,
        config: Optional["RequestConfig"] = None,
        parse_dates: bool = True,
    ):
        self.data = data
        self.config = config
        self.parse_dates = parse_dates

    def set_index(self, df: pd.DataFrame) -> pd.DataFrame:
        if "Tarih" in df.columns:
            df = df.assign(Tarih_string=df["Tarih"]).set_index("Tarih")
        return df

    def fix_column_names(self, df: pd.DataFrame) -> pd.DataFrame:
        def fix(string: str) -> str:
            if "tarih" in string.lower() or "week" in string.lower():
                return string
            return string.replace("_", ".")

        df = df.copy()
        df.columns = [fix(x) for x in df.columns]
        return df

    def _try_date(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.index.name is None:
            return df
        frequency = self.config.frequency if hasattr(self.config, "frequency") else None
        return try_date(df, frequency=frequency)

    def process_to_dataframe(self) -> pd.DataFrame:
        if self.data is False or self.data is None:
            raise EvdsRequestError("Failed to retrieve data from EVDS API.")
        try:
            df = json_to_df(self.data)
        except Exception as exc:
            raise EvdsRequestError(
                f"Failed to parse EVDS response into a DataFrame: {exc}"
            ) from exc

        if not isinstance(df, pd.DataFrame) or df.empty:
            raise EvdsEmptyDataError(
                "EVDS returned no observations for the requested series or date range."
            )

        df = make_df_float(df)
        df = self.set_index(df)
        df = self.fix_column_names(df)
        if self.parse_dates:
            df = self._try_date(df)
        return df

    def __call__(self, *args, **kwargs) -> pd.DataFrame:
        return self.process_to_dataframe()

