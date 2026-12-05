"""Frequency names, aliases and codes -> canonical name / EVDS URL part (offline tests)."""
import pytest

from evdspy.EVDSlocal.index_requests.get_series_indexes_utils import (
    FREQUENCY_NAMES,
    Frequency,
    freq_enum,
    normalize_frequency,
)
from evdspy.EVDSlocal.index_requests.user_requests.Request_config import RequestConfig
from evdspy.EVDSlocal.index_requests.get_series_indexes import get_series


@pytest.mark.parametrize("code, name", list(enumerate(FREQUENCY_NAMES, 1)))
def test_canonical_names_and_codes(code, name):
    assert normalize_frequency(name) == name
    assert normalize_frequency(code) == name
    assert normalize_frequency(str(code)) == name
    assert freq_enum(name) == f"&frequency={code}"
    assert freq_enum(code) == f"&frequency={code}"


@pytest.mark.parametrize(
    "value, expected",
    [
        ("Monthly", "monthly"),
        (" monthly ", "monthly"),
        ("MONTH", "monthly"),
        ("m", "monthly"),
        ("day", "daily"),
        ("business day", "business"),
        ("Business_Days", "business"),
        ("week", "weekly"),
        ("semi-monthly", "semimonthly"),
        ("quarter", "quarterly"),
        ("Q", "quarterly"),
        ("semiannual", "semiannually"),
        ("semi-annually", "semiannually"),
        ("half-yearly", "semiannually"),
        ("annual", "annually"),
        ("yearly", "annually"),
        ("year", "annually"),
        ("Y", "annually"),
        pytest.param(Frequency.monthly, "monthly", id="enum-monthly"),
        (None, None),
    ],
)
def test_aliases(value, expected):
    assert normalize_frequency(value) == expected


@pytest.mark.parametrize(
    "value", ["yeraly", "biweekly", "hourly", "", 0, 9, -1, "12", True, 5.0]
)
def test_invalid_frequency_raises(value):
    with pytest.raises(ValueError):
        normalize_frequency(value)


def test_request_config_uses_canonical_name():
    cfg = RequestConfig("TP.DK.USD.A.YTL", frequency="Yearly")
    assert cfg.frequency == "annually"
    assert cfg.freq_str() == "&frequency=8"
    assert RequestConfig("TP.DK.USD.A.YTL", frequency=6).frequency == "quarterly"
    assert RequestConfig("TP.DK.USD.A.YTL").frequency is None


def test_alias_and_name_build_same_request():
    a = get_series("TP.DK.USD.A.YTL", frequency="monthly", debug=True)
    b = get_series("TP.DK.USD.A.YTL", frequency=" Month ", debug=True)
    c = get_series("TP.DK.USD.A.YTL", frequency=5, debug=True)
    assert a == b == c


def test_get_series_unknown_frequency_raises_before_request():
    with pytest.raises(ValueError, match="Unknown frequency"):
        get_series("TP.DK.USD.A.YTL", frequency="yeraly", debug=True)
