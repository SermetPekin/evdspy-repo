"""JSON-based disk cache with dynamic TTL evaluation and silent logging."""

from datetime import date, datetime, timedelta
import hashlib
import json
import logging
from pathlib import Path
import time
from typing import Any, Optional, Union

logger = logging.getLogger("evdspy.cache")

DEFAULT_CACHE_DIR = Path.home() / ".cache" / "evdspy" / "json"
CacheTTL = Union[str, int, float, timedelta, None]


def _is_entry_fresh(cached_ts: float, ttl: CacheTTL, now: Optional[float] = None) -> bool:
    if ttl is None:
        ttl = "daily"
    now_ts = time.time() if now is None else now

    if isinstance(ttl, timedelta):
        ttl_seconds = ttl.total_seconds()
        return ttl_seconds > 0 and (now_ts - cached_ts) < ttl_seconds

    if isinstance(ttl, (int, float)) and not isinstance(ttl, bool):
        return ttl > 0 and (now_ts - cached_ts) < float(ttl)

    if isinstance(ttl, str):
        key = ttl.strip().lower()
        if key in ("nocache", "none", "off", "0"):
            return False
        now_dt = datetime.fromtimestamp(now_ts)
        cached_dt = datetime.fromtimestamp(cached_ts)
        if key in ("daily", "day", "default"):
            return cached_dt.date() == now_dt.date()
        if key in ("hourly", "hour"):
            return cached_dt.date() == now_dt.date() and cached_dt.hour == now_dt.hour
        raise ValueError(
            f"Unknown cache_ttl {ttl!r}. Use 'daily', 'hourly', 'nocache', seconds (int/float), or datetime.timedelta."
        )

    raise ValueError(
        f"Invalid cache_ttl {ttl!r}. Expected 'daily', 'hourly', 'nocache', seconds, or datetime.timedelta."
    )


class JsonDiskCache:
    """Lightweight JSON cache under ``~/.cache/evdspy/json``."""

    def __init__(self, cache_dir: Optional[Path] = None):
        self.cache_dir = Path(cache_dir) if cache_dir is not None else DEFAULT_CACHE_DIR

    def _entry_path(self, key: str) -> Path:
        digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
        return self.cache_dir / f"{digest}.json"

    def get(self, key: str, ttl: CacheTTL = "daily") -> tuple[bool, Any]:
        """Return ``(True, payload)`` on a fresh hit, else ``(False, None)``."""
        # Validate ttl eagerly even on cache miss
        _is_entry_fresh(0.0, ttl)
        path = self._entry_path(key)
        if not path.is_file():
            return False, None
        try:
            with path.open("r", encoding="utf-8") as fh:
                envelope = json.load(fh)
            ts = float(envelope["ts"])
            if _is_entry_fresh(ts, ttl):
                logger.debug("Cache hit for %s", key)
                return True, envelope["data"]
            logger.debug("Cache expired for %s", key)
            return False, None
        except Exception as exc:
            logger.debug("Ignoring unreadable cache entry %s: %s", path, exc)
            return False, None

    def set(self, key: str, data: Any) -> None:
        if data is None or isinstance(data, bool):
            return
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            path = self._entry_path(key)
            tmp_path = path.with_suffix(".json.tmp")
            envelope = {"ts": time.time(), "key": key, "data": data}
            with tmp_path.open("w", encoding="utf-8") as fh:
                json.dump(envelope, fh, ensure_ascii=False)
            tmp_path.replace(path)
            logger.debug("Cached response for %s", key)
        except Exception as exc:
            logger.debug("Failed to write cache entry for %s: %s", key, exc)


_DEFAULT_JSON_CACHE = JsonDiskCache()


def get_json_cache() -> JsonDiskCache:
    return _DEFAULT_JSON_CACHE
