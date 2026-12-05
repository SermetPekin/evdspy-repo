
import os
from pathlib import Path

from evdspy.EVDSlocal.config.apikey_class import ApikeyClass
from evdspy.EVDSlocal.config.dotenv import load_env


def _write_key_to_dotenv(api_key: str, dotenv_path: Path = None) -> Path:
    """Persist EVDS_API_KEY in a local .env file (replacing any existing entry)."""
    target = Path(dotenv_path) if dotenv_path is not None else Path.cwd() / ".env"
    lines = []
    replaced = False
    if target.is_file():
        for line in target.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("EVDS_API_KEY="):
                lines.append(f"EVDS_API_KEY={api_key}")
                replaced = True
            else:
                lines.append(line)
    if not replaced:
        lines.append(f"EVDS_API_KEY={api_key}")
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return target


def save_api_key_to_file(instance, api_key_answer: str):
    """Save EVDS_API_KEY to .env and activate it for the current session."""
    key = str(api_key_answer).strip()
    target = _write_key_to_dotenv(key)
    os.environ["EVDS_API_KEY"] = key
    ApikeyClass().set_api_key_runtime(value=key)
    print(f"EVDS_API_KEY saved to {target} (make sure .env is in .gitignore).")
    return key


def get_api_key_from_file_improved():
    """Deprecated: APIKEY_FOLDER storage has been removed in favor of .env / EVDS_API_KEY."""
    return False


def check_api_key_on_load():
    """Load EVDS_API_KEY from .env if present."""
    load_env()
