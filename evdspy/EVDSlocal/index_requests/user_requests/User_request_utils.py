# ................................................................. UserRequestUtils
import re
from typing import Any


class UserRequestUtils:
    @staticmethod
    def looks_like_datagroup(string: Any) -> bool:
        if not isinstance(string, str):
            return False
        return "bie_" in string

    @staticmethod
    def clean_chars(string: str) -> str:
        if UserRequestUtils().looks_like_datagroup(string):
            string = re.sub("[^0-9a-zA-Z._]+", "", string)
            return string
        string = string.replace("_", ".")
        string = re.sub("[^0-9a-zA-Z.]+", "", string)
        return string
