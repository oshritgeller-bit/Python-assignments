"""Shared fixtures for the Day 05 test suite, plus the result recorder behind TEST_REPORT.md.

Every test can call ``record(...)`` to say, in plain language, what it checked, why,
and what came out (with numbers). At the end of the session the records are joined
with pytest's pass/fail/skip outcome and written to ``tests/_output/results.json``;
``run_validation.py`` turns that file into the human-readable report.
"""

from __future__ import annotations

import json
import os
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pytest

TESTS = Path(__file__).resolve().parent
APP = TESTS.parent
sys.path.insert(0, str(APP))
sys.path.insert(0, str(TESTS))

DATA = TESTS / "data"
OUTPUT = TESTS / "_output"
CROP_PATH = DATA / "biofilm_crop.ome.tif"
CROP_META = json.loads((DATA / "biofilm_crop.json").read_text())
ND2_PATH = Path(os.environ.get("BIOFILM_ND2", APP.parent / "OD0.001_24h_deep_001.nd2"))

_RECORDS: dict[str, list[dict]] = {}
_OUTCOMES: dict[str, dict] = {}


def pytest_addoption(parser):
    parser.addoption("--full", action="store_true", help="also run full-resolution (2048²) analyses of the ND2")


def pytest_collection_modifyitems(config, items):
    if config.getoption("--full"):
        return
    skip = pytest.mark.skip(reason="full-resolution run: add --full (takes several minutes)")
    for item in items:
        if "full_resolution" in item.keywords:
            item.add_marker(skip)


def _jsonable(value):
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        value = float(value)
        return round(value, 6) if np.isfinite(value) else None
    if isinstance(value, np.bool_):
        return bool(value)
    return value


@pytest.fixture
def record(request):
    """record(title, what=..., why=..., result=..., metrics={...}, category=..., interface=..., dataset=...)"""
    node_id = request.node.nodeid

    def _record(title: str, *, what: str, why: str, result: str, metrics: dict | None = None,
                category: str, interface: str = "core", dataset: str = "", figure: dict | None = None):
        _RECORDS.setdefault(node_id, []).append(_jsonable({
            "title": title, "what": what, "why": why, "result": result,
            "metrics": metrics or {}, "category": category, "interface": interface,
            "dataset": dataset, "figure": figure,
        }))

    return _record


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    entry = _OUTCOMES.setdefault(item.nodeid, {"outcome": "passed", "duration": 0.0, "message": ""})
    entry["duration"] += report.duration
    if report.skipped:
        entry["outcome"] = "skipped"
        entry["message"] = str(report.longrepr[2]) if isinstance(report.longrepr, tuple) else str(report.longrepr)
    elif report.failed:
        entry["outcome"] = "failed"
        entry["message"] = (report.longreprtext or "")[-1500:]


def pytest_sessionfinish(session, exitstatus):
    OUTPUT.mkdir(exist_ok=True)
    tests = []
    for node_id, outcome in _OUTCOMES.items():
        tests.append({"id": node_id, **outcome, "records": _RECORDS.get(node_id, [])})
    payload = {
        "created": time.strftime("%Y-%m-%d %H:%M"),
        "python": sys.version.split()[0],
        "platform": f"{platform.system()} {platform.machine()}",
        "cpu": platform.processor() or platform.machine(),
        "nd2Available": ND2_PATH.exists(),
        "tests": tests,
    }
    name = os.environ.get("STACK_STUDIO_RESULTS", "results.json")
    (OUTPUT / name).write_text(json.dumps(payload, indent=1, ensure_ascii=False))


# ---------------------------------------------------------------- data


@pytest.fixture(scope="session")
def crop_stack():
    from stack_analysis import load_image_file

    return load_image_file(str(CROP_PATH))


@pytest.fixture(scope="session")
def nd2_path():
    if not ND2_PATH.exists():
        pytest.skip(f"Original ND2 not on this computer ({ND2_PATH.name}); set BIOFILM_ND2 to its path.")
    return ND2_PATH


@pytest.fixture(scope="session")
def cells3d_stack():
    from stack_analysis import load_cells3d

    try:
        return load_cells3d()
    except RuntimeError as exc:
        pytest.skip(f"cells3d unavailable (needs internet once): {exc}")


def settings(**overrides):
    from analysis_service import DEFAULT_SETTINGS

    return {**DEFAULT_SETTINGS, **overrides}


def mean_ci(values, confidence=0.95):
    """Mean and the half-width of its Student-t confidence interval."""
    from scipy import stats

    values = np.asarray(values, dtype=float)
    if values.size < 2:
        return float(values.mean()), float("nan")
    half = stats.t.ppf((1 + confidence) / 2, values.size - 1) * values.std(ddof=1) / np.sqrt(values.size)
    return float(values.mean()), float(half)
