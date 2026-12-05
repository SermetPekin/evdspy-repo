"""In-memory API key validation cache (no workspace APIKEY_FOLDER files)."""

from dataclasses import dataclass
from typing import Callable, Dict

from evdspy.EVDSlocal.common.colors import (
    print_with_creating_style,
    print_with_failure_style,
    print_with_success_style,
    print_with_updating_style,
)
from evdspy.EVDSlocal.config.config import config
from evdspy.EVDSlocal.manual_requests.prepare import basic_for_test

testing = False
test_apikeys_success = ("s1", "s2", "s3", "s4", "testApiKeyMock")
test_apikeys_fails = ("f1", "f2")
common_test_words = ("test", "t", "api", "key", "apikey", "tested")

_CHECKED_KEYS_CACHE: Dict[str, bool] = {}


@dataclass
class Checked:
    never_checked: bool
    checked_before_and_passed: bool
    checked_before_and_failed: bool


def check_if_api_key_was_checked_before(api_key: str) -> Checked:
    if api_key not in _CHECKED_KEYS_CACHE:
        return Checked(True, False, False)
    passed = _CHECKED_KEYS_CACHE[api_key]
    return Checked(False, passed, not passed)


def apikey_works(api_key, check_func_request: Callable = basic_for_test, testing_=False):
    result = apikey_works_helper(
        api_key=api_key, check_func_request=check_func_request, testing_=testing_
    )
    if result:
        print_with_success_style("Your api key was tested with success.")
    else:
        print_with_failure_style("Your api key test failed.")
    return result


def apikey_works_helper(api_key, check_func_request: Callable = basic_for_test, testing_=False):
    ans = check_if_api_key_was_checked_before(api_key)
    if not ans.never_checked:
        return ans.checked_before_and_passed

    if (
        testing
        or testing_
        or config.current_mode_is_test
        or api_key in test_apikeys_success
        or api_key in test_apikeys_fails
        or api_key in common_test_words
    ):
        status_ok = api_key in test_apikeys_success
        print_with_creating_style("key check (test mode):", status_ok)
    else:
        print_with_updating_style("Validating EVDS API key...")
        status_ok = bool(check_func_request(api_key))

    _CHECKED_KEYS_CACHE[api_key] = status_ok
    return status_ok


__all__ = ["apikey_works"]
