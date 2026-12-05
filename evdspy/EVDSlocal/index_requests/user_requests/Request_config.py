# ................................................................... RequestConfig
from dataclasses import dataclass, field
from typing import Union, Optional

# from evdspy import default_start_date_fnc, default_end_date_fnc
from evdspy.EVDSlocal.components.excel_class import replace_all
from evdspy.EVDSlocal.index_requests.get_series_indexes_utils import (
    DateLike,
    freq_enum,
    normalize_aggregation,
    normalize_date,
    normalize_formula,
    normalize_frequency,
    correct_types,
    AggregationType,
    Formulas,
    default_start_date_fnc,
    default_end_date_fnc,
)
from evdspy.EVDSlocal.index_requests.user_requests.Serialize import Serialize
from evdspy.EVDSlocal.index_requests.user_requests.User_req_typings import (
    T_tuple_str_int_None,
    T_str_tuple_None,
    T_str_int_None,
)
from evdspy.EVDSlocal.index_requests.user_requests.User_request_utils import (
    UserRequestUtils,
)


@dataclass
class RequestConfig(Serialize):
    index: Union[str, tuple[str, ...], list[str, ...]]
    start_date: Optional[DateLike] = field(default_factory=default_start_date_fnc)
    end_date: Optional[DateLike] = field(default_factory=default_end_date_fnc)
    frequency: T_str_int_None = None
    formulas: T_tuple_str_int_None = None
    aggregation: T_str_tuple_None = None
    cache: bool = False
    cache_name: str = ""
    initial_index = None
    # series_url_instance: SeriesUrlClass = SeriesUrlClass()
    """
    Represents a user request for fetching data series from a specified source.
    This class encapsulates the details necessary to construct and execute a data retrieval request,
    handling various configurations like date ranges, frequency, and data aggregation types. It
    also manages proxy settings and caching mechanisms to optimize data retrieval operations.
    Attributes:
        index (Union[str, Tuple[str]]): The identifier(s) for the data series to fetch.
        start_date (str): The start date for the data retrieval in 'DD-MM-YYYY' format.
        end_date (str): The end date for the data retrieval in 'DD-MM-YYYY' format.
        frequency (Union[str, int, None]): The frequency at which data should be retrieved.
        formulas (Union[str, int, Tuple[str, int], None]): The calculation types to apply to the data.
        aggregation (Union[str, Tuple[str], None]): The aggregation methods to apply to the data.
        cache (bool): Enables or disables caching of the request results.
        cache_name (str): The name under which to store the cached results, if caching is enabled.
        series_url_instance (SeriesUrlClass): An instance of SeriesUrlClass to handle URL creation.
    Methods:
        __post_init__: Initializes further attributes and performs checks after the basic initialization.
    Raises:
        ValueError: If the index is in an invalid format or necessary attributes are missing.
    """

    def check_type(self):
        if UserRequestUtils.looks_like_datagroup(self.initial_index):
            return "datagroup"
        return "series"

    def __post_init__(self):
        self.initial_index = self.index
        if self.start_date is None:
            self.start_date = default_start_date_fnc()
        if self.end_date is None:
            self.end_date = default_end_date_fnc()
        self.start_date = normalize_date(self.start_date)
        self.end_date = normalize_date(self.end_date)
        # canonical name ("monthly", ...) so URL building, date parsing and caching agree;
        # raises ValueError for unknown values instead of silently returning daily data
        self.frequency = normalize_frequency(self.frequency)
        self.correct_index()
        self.correct_formulas_aggr()
        self.check()

    def upper_index(self) -> None:
        def upper(string: str) -> str:
            if UserRequestUtils.looks_like_datagroup(self.initial_index):
                return string
            return string.upper()

        self.index = tuple(map(upper, self.index))

    def clean(self) -> None:
        self.index = tuple(map(UserRequestUtils.clean_chars, self.index))

    def correct_index(self):
        if isinstance(self.index, (int, float, bool)) or self.index is None:
            raise ValueError("index must be a non-empty series code string or sequence of strings.")
        if isinstance(self.index, str) and ("\n" in self.index or "\t" in self.index):
            self.index = self.template_to_tuple(self.index)
        self.index = (
            (self.index,)
            if not isinstance(self.index, (tuple, list))
            else tuple(self.index)
        )
        self.clean()
        self.index = tuple(x for x in self.index if x)
        self.upper_index()
        self.check_index()

    def correct_formulas_aggr(self):
        self.formulas = self.correct_type_to_tuple(self.formulas, param_name="formulas")
        if self.formulas is not None:
            self.formulas = tuple(normalize_formula(x) for x in self.formulas)
        self.aggregation = self.correct_type_to_tuple(
            self.aggregation, param_name="aggregation"
        )
        if self.aggregation is not None:
            self.aggregation = tuple(normalize_aggregation(x) for x in self.aggregation)

    def correct_type_to_tuple(
        self, value: any, param_name: str = "parameter"
    ) -> Optional[tuple]:
        if value is None:
            return None
        if isinstance(value, (list, tuple)):
            if len(value) == len(self.index):
                return tuple(value)
            if len(value) == 1:
                return tuple(value[0] for _ in self.index)
            raise ValueError(
                f"{param_name} length ({len(value)}) must be 1 or match the number of series ({len(self.index)})."
            )
        return tuple(value for _ in self.index)

    @staticmethod
    def template_to_tuple(index: str) -> tuple:
        def clean(string: str):
            string_  = string.strip().split("#")[0].split(" ")[0].split("\t")[0].strip() 
            return string_ if len(string_) > 3 else None
            
        t = tuple(clean(x) for x in index.splitlines())
        return tuple(x for x in t if x is not None and len(x) > 3)

    def check_index(self) -> None:
        if not self.index:
            raise ValueError("index must contain at least one series or datagroup code.")

    def freq_str(self) -> str:
        if self.frequency is None:
            return ""
        return freq_enum(self.frequency)

    def agr_form_type_to_str(
        self, value: Optional[tuple], part_name="aggregationTypes"
    ):
        if value is None:
            return ""
        value = tuple(map(str, value))
        string = "-".join(value)
        return f"&{part_name}=" + string

    def aggregation_type_to_str(self) -> str:
        self.aggregation = correct_types(self.aggregation, enum_class=AggregationType)
        return self.agr_form_type_to_str(self.aggregation, "aggregationTypes")

    def formulas_to_str(self) -> str:
        self.formulas = correct_types(self.formulas, enum_class=Formulas)
        return self.agr_form_type_to_str(self.formulas, "formulas")

    def check(self) -> None:
        if self.formulas is not None and len(self.formulas) != len(self.index):
            raise ValueError(
                f"formulas length ({len(self.formulas)}) must match index length ({len(self.index)})."
            )
        if self.aggregation is not None and len(self.aggregation) != len(self.index):
            raise ValueError(
                f"aggregation length ({len(self.aggregation)}) must match index length ({len(self.index)})."
            )
        if self.frequency is not None and not isinstance(self.frequency, (int, str)):
            raise ValueError(f"Invalid frequency type: {type(self.frequency).__name__}")

    def create_series_part(self) -> str:
        indexes = self.index
        if isinstance(indexes, str):
            indexes = tuple([indexes])
        return "-".join(indexes)
