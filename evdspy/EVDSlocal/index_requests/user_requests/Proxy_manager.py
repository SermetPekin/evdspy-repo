# ....................................................................... ProxyManager
from dataclasses import dataclass
import os
from typing import Any, List, Optional, Union


def get_proxies_env_helper(a, b, a1, b1):
    def get_one(x, y):
        if x is None:
            return y
        return x

    a = get_one(a, a1)
    b = get_one(b, b1)

    if a is None and b is None:
        return False
    if a and not b:
        return {"http": a}
    if b and not a:
        return {"https": b}
    return {
        "http": a,
        "https": b,
    }


def get_proxies_env():
    from evdspy.EVDSlocal.config.dotenv import load_env

    load_env()
    a = os.getenv("http_proxy")
    a1 = os.getenv("PROXY_http")
    b = os.getenv("https_proxy")
    b1 = os.getenv("PROXY_https")
    return get_proxies_env_helper(a, b, a1, b1)


@dataclass
class ProxyManager:
    proxy: Optional[str] = None
    proxies: Optional[dict[Any, Any]] = None
    no_proxy : bool = False 
    
    def get_proxies(self) -> Optional[dict[Any, Any]]:
        if set_without_proxy() or self.no_proxy :  
            return None 
        env_proxy = get_proxies_env()
        if self.proxies is None:
            if self.proxy is None:
                if env_proxy:
                    proxies = env_proxy
                else:
                    proxies = None
            else:
                proxies = self.get_proxies_helper()
        else:
            proxies = self.proxies
        return proxies

    def get_proxies_helper(self) -> Optional[dict[Any, Any]]:
        if self.proxy is None or self.no_proxy :
            return None
        proxy = self.proxy
        proxies = {
            'http': proxy,
            'https': proxy,
        }
        return proxies



import os
from typing import List, Union


def is_no_proxy_configured(domains: Union[str, List[str]]) -> bool:
    if isinstance(domains, str):
        domains = [domains]

    no_proxy = os.environ.get("no_proxy") or os.environ.get("NO_PROXY", "")
    no_proxy = no_proxy.lower()

    if not no_proxy:
        return False

    no_proxy_domains = [d.strip().lower() for d in no_proxy.split(",") if d.strip()]

    for domain in domains:
        domain = domain.strip().lower()
        if not domain:
            continue

        if domain in no_proxy_domains:
            return True

        if domain.startswith("*"):
            wildcard_suffix = domain[1:]
            for no_proxy_domain in no_proxy_domains:
                if no_proxy_domain.endswith(wildcard_suffix):
                    return True

    return False

def set_without_proxy():
    import os 
    domains_to_check = ["evds3.tcmb.gov.tr", "*.tcmb.gov.tr" ] 
    return is_no_proxy_configured(domains_to_check)
