from dataclasses import dataclass
import logging
from pathlib import Path
from typing import Callable, List

import pandas as pd

from evdspy.EVDSlocal.utils.utils_general import get_random_hash

logger = logging.getLogger("evdspy.excel")


def replace_all(name: str, char: str, nchar: str) -> str:
    if char not in name:
        return name
    name = name.replace(char, nchar)
    return replace_all(name, char, nchar)


def name_ext_format(name: str, ext: str) -> Path:
    if "." + ext in name:
        return Path(f"{name}")
    return Path(f"{name}.{ext}")


def correct_folder(name: str, ext: str = "xlsx") -> Path:
    name = name.replace("\\", "/")
    name = name.replace("//", "/")
    parts = name.split("/")
    if len(parts) == 1:
        return name_ext_format(name, ext)
    folder = None
    for part in parts:
        if folder is None:
            folder = Path(part)
        else:
            folder = folder / part
    return name_ext_format(str(folder), ext)


@dataclass
class ExcelSaveClass:
    df: pd.DataFrame
    file_name: str
    excel_out_ext: str = "xlsx"

    def out_name_format(self, name: str) -> Path:
        return correct_folder(name, self.excel_out_ext)

    def save_with_name(self) -> bool:
        self.current_file_created = self.out_name_format(self.file_name)
        self.df.to_excel(self.current_file_created)
        return True

    def save_with_diff_name(self) -> bool:
        h = get_random_hash(5)
        self.current_file_created = self.out_name_format(f"{self.file_name}-{h}")
        self.df.to_excel(self.current_file_created)
        return True

    def try_in_order(self, f_list: List[Callable]):
        for index, f in enumerate(f_list):
            result = self.try_this(f)
            if result:
                return index, result
        return -1, False

    def try_this(self, f: Callable) -> bool:
        try:
            f()
            return True
        except Exception as exc:
            logger.warning("Failed to write Excel file: %s", exc)
            return False

    def save_excel__(self) -> bool:
        index, _ = self.try_in_order(
            [
                self.save_with_name,
                self.save_with_diff_name,
            ]
        )
        if index > -1:
            logger.info("Created Excel file: %s", self.current_file_created)
            return True
        logger.warning("File %s could not be created.", self.current_file_created)
        return False
