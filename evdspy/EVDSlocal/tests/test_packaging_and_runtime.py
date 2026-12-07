"""Packaging, clean-runtime, .env isolation, and zero-side-effect tests.

These tests run in isolated subprocesses so they catch issues that in-process
pytest suites miss (e.g. accidental runtime imports of pytest or rich,
.env loading in fresh directories, or unwanted CWD file creation).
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

import evdspy
from evdspy import __version__
from evdspy.EVDSlocal.config.config import config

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


def test_every_public_export_imports_without_pytest_or_rich(tmp_path):
    """No runtime module may depend on pytest, rich, or streamlit, nor write files to CWD."""
    code = """
import sys
sys.modules["pytest"] = None
sys.modules["rich"] = None
sys.modules["streamlit"] = None

import evdspy
for name in evdspy.__all__:
    obj = getattr(evdspy, name)
    assert obj is not None, f"Export {name} is None"

# Exercise dry-run request path without pytest or rich
cfg = evdspy.get_series("TP.DK.USD.A.YTL", start_date="2024-01-01", frequency="month", debug=True)
assert cfg.frequency == "monthly"
assert cfg.start_date == "01-01-2024"
"""
    proc = _run_python(code, cwd=tmp_path)
    assert proc.returncode == 0, f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
    # Importing and using evdspy must never litter the user's working directory
    assert list(tmp_path.iterdir()) == []


def test_fresh_process_auto_loads_dotenv_from_cwd_and_parent(tmp_path):
    """A fresh script importing evdspy finds .env in cwd or parent directories."""
    (tmp_path / ".env").write_text("EVDS_API_KEY=DOTENV_AUTO_KEY_99\n", encoding="utf-8")
    nested = tmp_path / "notebooks" / "analysis"
    nested.mkdir(parents=True)

    code = """
import sys
sys.modules["pytest"] = None
sys.modules["rich"] = None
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
sys.modules["rich"] = None
from evdspy import get_series, EvdsAuthError
try:
    get_series("TP.DK.USD.A.YTL")
    raise SystemExit("Expected EvdsAuthError")
except EvdsAuthError:
    pass
"""
    proc = _run_python(code, cwd=tmp_path)
    assert proc.returncode == 0, f"stderr:\n{proc.stderr}"
    assert list(tmp_path.iterdir()) == []


def test_fresh_process_lazy_dotenv_after_import(tmp_path):
    """Calling load_dotenv() or setting os.environ AFTER importing evdspy works."""
    code = """
import os, sys
sys.modules["pytest"] = None
sys.modules["rich"] = None
from evdspy.EVDSlocal.index_requests.user_requests.Api_requester import _resolve_api_key_lazily

assert _resolve_api_key_lazily(check=False) is False
os.environ["EVDS_API_KEY"] = "SET_AFTER_IMPORT_KEY"
assert _resolve_api_key_lazily(check=True) == "SET_AFTER_IMPORT_KEY"
"""
    proc = _run_python(code, cwd=tmp_path)
    assert proc.returncode == 0, f"stderr:\n{proc.stderr}"


def test_pyproject_version_and_dependency_hygiene():
    """Verify pyproject.toml matches __version__ and keeps pytest/rich out of runtime deps."""
    raw = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")

    if tomllib is not None:
        pyproject = tomllib.loads(raw)
        poetry = pyproject["tool"]["poetry"]
        assert poetry["version"] == __version__ == evdspy.__version__ == config.version

        runtime_deps = poetry["dependencies"]
        assert "pytest" not in runtime_deps, "pytest must be a dev dependency, not a runtime dependency"
        assert "rich" not in runtime_deps, "rich is no longer needed by the pure SDK"
        assert "streamlit" in runtime_deps, "streamlit should be declared for evdspy ui / evdspy app (py3.11+)"
        st_spec = runtime_deps["streamlit"]
        assert isinstance(st_spec, dict) and "3.11" in st_spec.get("python", ""), (
            "streamlit must be restricted to Python 3.11+ so Python 3.10 installs succeed"
        )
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
        assert "\nrich" not in deps_section
        assert "\nstreamlit" in deps_section and ">=3.11" in deps_section

    assert (REPO_ROOT / "evdspy" / "py.typed").is_file(), "PEP 561 py.typed marker must exist"


def test_cli_runs_cleanly_without_pytest_or_rich(tmp_path):
    code = """
import sys
sys.modules["pytest"] = None
sys.modules["rich"] = None
from evdspy import console_main
assert console_main(["help"]) == 0
assert console_main(["version"]) == 0
"""
    proc = _run_python(code, cwd=tmp_path)
    assert proc.returncode == 0, f"stderr:\n{proc.stderr}"
    assert list(tmp_path.iterdir()) == []


def test_ui_and_app_aliases_behave_identically(monkeypatch):
    import evdspy
    import evdspy.ui as ui_mod

    calls = []

    def fake_launch(port=None, extra_args=()):
        calls.append((port, tuple(extra_args)))
        return 0

    monkeypatch.setattr(ui_mod, "launch", fake_launch)

    assert evdspy.console_main(["ui"]) == 0
    assert evdspy.console_main(["app"]) == 0
    assert evdspy.console_main(["ui", "--port", "8600", "--server.headless", "true"]) == 0
    assert evdspy.console_main(["app", "--port", "8600", "--server.headless", "true"]) == 0
    assert evdspy.ui(port=8700, extra_args=("--browser.gatherUsageStats=false",)) == 0
    assert evdspy.app(port=8700, extra_args=("--browser.gatherUsageStats=false",)) == 0

    assert calls == [
        (None, ()),
        (None, ()),
        (8600, ("--server.headless", "true")),
        (8600, ("--server.headless", "true")),
        (8700, ("--browser.gatherUsageStats=false",)),
        (8700, ("--browser.gatherUsageStats=false",)),
    ]
