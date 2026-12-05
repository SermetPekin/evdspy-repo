import logging
import os
from pathlib import Path
import shutil

logger = logging.getLogger("evdspy.cache")


def clear_cache_folder(cache_folder_path: Path):
    normalized = str(cache_folder_path).replace("\\", "/")
    if "cache/evdspy" not in normalized:
        logger.warning(
            "Refusing to clear %s: does not look like an evdspy cache directory.",
            cache_folder_path,
        )
        return
    if not os.path.exists(cache_folder_path):
        logger.info("Cache folder %s does not exist.", cache_folder_path)
        return

    for filename in os.listdir(cache_folder_path):
        file_path = os.path.join(cache_folder_path, filename)
        try:
            if os.path.isfile(file_path) or os.path.islink(file_path):
                os.unlink(file_path)
            elif os.path.isdir(file_path):
                shutil.rmtree(file_path)
        except Exception as exc:
            logger.warning("Failed to delete %s: %s", file_path, exc)

    logger.info("Cleared evdspy cache folder %s.", cache_folder_path)


def clear_cache():
    cache_folder = Path.home() / ".cache" / "evdspy"
    clear_cache_folder(cache_folder)

