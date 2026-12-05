"""Shared pytest fixtures for evdspy tests."""

import pytest
import requests

from evdspy.EVDSlocal.config.apikey_class import ApikeyClass
from evdspy.EVDSlocal.requests_.json_cache import JsonDiskCache


class FakeResponse(requests.Response):
    """Deterministic requests.Response double for offline tests."""

    def __init__(self, status_code: int = 200, json_data=None, text_body: str = "", headers=None):
        super().__init__()
        self.status_code = status_code
        self._json_data = json_data
        self._content = text_body.encode("utf-8")
        if headers:
            self.headers.update(headers)

    def json(self, **kwargs):
        if isinstance(self._json_data, Exception):
            raise self._json_data
        return self._json_data


@pytest.fixture
def fake_response():
    return FakeResponse


@pytest.fixture
def isolated_cache(monkeypatch, tmp_path):
    """Redirect evdspy's JSON disk cache to an isolated temporary directory."""
    cache = JsonDiskCache(cache_dir=tmp_path / "json_cache")
    monkeypatch.setattr(
        "evdspy.EVDSlocal.index_requests.user_requests.Api_requester.get_json_cache",
        lambda: cache,
    )
    return cache


@pytest.fixture
def clean_auth(monkeypatch):
    """Isolate auth state from any local .env or in-memory ApikeyClass keys."""
    monkeypatch.delenv("EVDS_API_KEY", raising=False)
    monkeypatch.setattr("evdspy.EVDSlocal.config.dotenv.load_env", lambda verbose=False: None)
    ak = ApikeyClass()
    monkeypatch.setattr(ak.APIKEYDict.runtime_apikey, "value", False)
    monkeypatch.setattr(ak.APIKEYDict.from_file_apikey, "value", False)
    monkeypatch.setattr(ak.APIKEYDict.from_file_options_api_key, "value", False)
    monkeypatch.setattr(
        "evdspy.EVDSlocal.index_requests.user_requests.Api_requester.ApiClassWhileTesting",
        lambda: (lambda: False),
    )
    return ak
