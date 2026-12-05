
from ..common.common_imports import *
from dataclasses import dataclass, field
from ..utils.utils_general import *
from ..components.options_class import Options
from evdspy.EVDSlocal.config.apikey_class import *
from evdspy.EVDSlocal.config.dotenv import load_env
from ..components.options_class import load_options
from typing import Optional 


def get_if_attr_exist(pred, f):
    if pred:
        return f(pred)
    return False
@dataclass
class Credentials:
    options_: Options = field(default_factory=load_options)
    apiKey: Optional[any] = False
    proxy = False
    address: str = "https://evds3.tcmb.gov.tr/igmevdsms-dis/"
    def __post_init__(self):
        self.apikeyobj = field(default_factory=ApikeyClass)
        self.get_api_keys()
        if hasattr(self.options_, "proxy_file"):
            self.proxy = get_proxy_from_file(self.options_.proxy_file)
    def get_api_keys(self):
        load_env()
        self.apikeyobj = ApikeyClass()
    def __repr__(self):
        return f"""
        apikey: obscured(read_successfully)
        proxy : obscured(read_successfully)
        adres:{self.address}
        """
__all__ = [
    'Credentials'
]