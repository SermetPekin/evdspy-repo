"""Packaging, clean-runtime, .env isolation, and security-hygiene tests.

These tests run in isolated subprocesses so they catch issues that in-process
pytest suites miss (e.g. accidental runtime imports of pytest, broken lazy
exports, .env loading in fresh directories, or unwanted APIKEY_FOLDER creation).
"""

import os
from pathlib import Path
import re
import subprocess
import sys

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:
    try:
        import tomli as tomllib  # type: ignore[no-redef]
    except ModuleNotFoundError:
        tomllib = None  # type: ignore[assignment]

import pytest

import evdspy
from evdspy import __version__
from evdspy.EVDSlocal.config.config import config
from evdspy.EVDSlocal.initial_setup.api_key_save import (
    get_api_key_from_file_improved,
    save_api_key_to_file,
)
from evdspy.EVDSlocal.requests_.lower_energy import apikey_works

REPO_ROOT = Path(__file__).resolve().parents[3]


def _run_python(code: str, cwd: Path, env_overrides=None) -> subprocess.CompletedProcess:
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("EVDS_API_KEY", "START_DATE", "END_DATE")
    }
    env["PYTHONPATH"] = str(REPO_ROOT)
    if env_overrides:
        env.update(env_overrides)
    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_every_public_export_imports_without_pytest(tmp_path):
    """No runtime module may depend on pytest being installed."""
    code = """
import sys
sys.modules["pytest"] = None

import evdspy
for name in evdspy.__all__:
    obj = getattr(evdspy, name)
    assert obj is not None, f"Export {name} is None"

# Exercise dry-run request path without pytest
cfg = evdspy.get_series("TP.DK.USD.A.YTL", start_date="2024-01-01", frequency="month", debug=True)
assert cfg.frequency == "monthly"
assert cfg.start_date == "01-01-2024"
"""
    proc = _run_python(code, cwd=tmp_path)
    assert proc.returncode == 0, f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"


def test_fresh_process_auto_loads_dotenv_from_cwd_and_parent(tmp_path):
    """A fresh script importing evdspy finds .env in cwd or parent directories."""
    (tmp_path / ".env").write_text("EVDS_API_KEY=DOTENV_AUTO_KEY_99\n", encoding="utf-8")
    nested = tmp_path / "notebooks" / "analysis"
    nested.mkdir(parents=True)

    code = """
import sys
sys.modules["pytest"] = None
from evdspy.EVDSlocal.index_requests.user_requests.Api_requester import _resolve_api_key_lazily
assert _resolve_api_key_lazily(check=True) == "DOTENV_AUTO_KEY_99"
"""
    for run_dir in (tmp_path, nested):
        proc = _run_python(code, cwd=run_dir)
        assert proc.returncode == 0, f"dir={run_dir}\nstderr:\n{proc.stderr}"


def test_fresh_process_without_key_raises_evds_auth_error(tmp_path):
    """Without .env or EVDS_API_KEY, requests raise EvdsAuthError cleanly."""
    code = """
import sys
sys.modules["pytest"] = None
from evdspy import get_series, EvdsAuthError
try:
    get_series("TP.DK.USD.A.YTL")
    raise SystemExit("Expected EvdsAuthError")
except EvdsAuthError:
    pass
"""
    proc = _run_python(code, cwd=tmp_path)
    assert proc.returncode == 0, f"stderr:\n{proc.stderr}"


def test_fresh_process_lazy_dotenv_after_import(tmp_path):
    """Calling load_dotenv() or setting os.environ AFTER importing evdspy works."""
    code = """
import os, sys
sys.modules["pytest"] = None
from evdspy import get_series, EvdsAuthError
from evdspy.EVDSlocal.index_requests.user_requests.Api_requester import _resolve_api_key_lazily

assert _resolve_api_key_lazily(check=False) is False
os.environ["EVDS_API_KEY"] = "SET_AFTER_IMPORT_KEY"
assert _resolve_api_key_lazily(check=True) == "SET_AFTER_IMPORT_KEY"
"""
    proc = _run_python(code, cwd=tmp_path)
    assert proc.returncode == 0, f"stderr:\n{proc.stderr}"


def test_save_writes_dotenv_and_never_creates_apikey_folder(monkeypatch, tmp_path):
    """APIKEY_FOLDER must never be created; save() persists to .env instead."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("EVDS_API_KEY", raising=False)

    # Pre-existing unrelated env var must be preserved
    (tmp_path / ".env").write_text("OTHER_VAR=hello\nEVDS_API_KEY=OLD_KEY\n", encoding="utf-8")

    class _Dummy:
        def wait(self, n):
            pass

    saved = save_api_key_to_file(_Dummy(), "NEW_CLEAN_KEY")
    assert saved == "NEW_CLEAN_KEY"
    assert os.environ.get("EVDS_API_KEY") == "NEW_CLEAN_KEY"
    assert get_api_key_from_file_improved() is False

    content = (tmp_path / ".env").read_text(encoding="utf-8")
    assert "OTHER_VAR=hello" in content
    assert "EVDS_API_KEY=NEW_CLEAN_KEY" in content
    assert "OLD_KEY" not in content

    # Also verify apikey_works does not create APIKEY_FOLDER or --Test--
    assert apikey_works("s1") is True
    assert apikey_works("f1") is False
    assert not (tmp_path / "APIKEY_FOLDER").exists()
    assert not (tmp_path / "--Test--").exists()


def test_pyproject_version_and_dependency_hygiene():
    """Verify pyproject.toml matches __version__ and keeps test tools out of runtime deps."""
    raw = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")

    if tomllib is not None:
        pyproject = tomllib.loads(raw)
        poetry = pyproject["tool"]["poetry"]
        assert poetry["version"] == __version__ == evdspy.__version__ == config.version

        runtime_deps = poetry["dependencies"]
        assert "pytest" not in runtime_deps, "pytest must be a dev dependency, not a runtime dependency"
        assert "3.10" in runtime_deps["python"]
        assert "dev-dependencies" not in poetry, "Use Poetry 2.x [tool.poetry.group.dev.dependencies]"
        assert "pytest" in poetry["group"]["dev"]["dependencies"]
        assert "Programming Language :: Python :: 3.9" not in poetry["classifiers"]
    else:
        # Python 3.10 fallback when neither tomllib nor tomli is installed
        m = re.search(r'^version\s*=\s*"([^"]+)"', raw, re.MULTILINE)
        assert m and m.group(1) == __version__ == evdspy.__version__ == config.version
        assert "[tool.poetry.dev-dependencies]" not in raw
        assert "[tool.poetry.group.dev.dependencies]" in raw
        assert "Programming Language :: Python :: 3.9" not in raw
        deps_section = raw.split("[tool.poetry.dependencies]", 1)[1].split("[tool.poetry.", 1)[0]
        assert "\npytest" not in deps_section


    assert (REPO_ROOT / "evdspy" / "py.typed").is_file(), "PEP 561 py.typed marker must exist"


def test_cli_help_runs_cleanly_without_pytest(tmp_path):
    code = """
import sys
sys.modules["pytest"] = None
from evdspy import console_main
console_main(["help"])
"""
    proc = _run_python(code, cwd=tmp_path)
    assert proc.returncode == 0, f"stderr:\n{proc.stderr}"
