"""Project-level pytest plugin: environment selection and Allure metadata.
Fixtures live in tests/conftest.py."""
import logging
import os
import platform
import shutil
from pathlib import Path

import allure
import pytest

from core.config import DEFAULT_ENV, ROOT, available_envs, load_settings

ALLURE_DIR = ROOT / "allure"


def pytest_addoption(parser):
    parser.addoption(
        "--env",
        action="store",
        default=None,
        help=f"environment from config/envs/ ({', '.join(available_envs())}); "
             f"default: ENV variable or {DEFAULT_ENV!r}",
    )


def pytest_configure(config):
    try:
        config.settings = load_settings(config.getoption("--env"))
    except ValueError as err:
        raise pytest.UsageError(str(err)) from None
    # LOG_LEVEL from the environment file controls how much of the HTTP traffic is logged.
    logging.getLogger("http").setLevel(config.settings.log_level)


def pytest_report_header(config):
    s = config.settings
    return f"Environment: {s.env} -> {s.base_url}"


def pytest_collection_modifyitems(config, items):
    """Allure metadata derived from the code, so tests don't repeat it:
    - a readable title from the function name, unless @allure.title is set;
    - severity: smoke tests are critical, negative ones minor, the rest normal."""
    for item in items:
        func = getattr(item, "function", None)
        if func is not None and not hasattr(func, "__allure_display_name__"):
            title = func.__name__.removeprefix("test_").replace("_", " ").capitalize()
            if hasattr(item, "callspec"):
                title += " [{param_id}]"
            func.__allure_display_name__ = title

        if item.get_closest_marker("smoke"):
            level = allure.severity_level.CRITICAL
        elif item.get_closest_marker("negative"):
            level = allure.severity_level.MINOR
        else:
            level = allure.severity_level.NORMAL
        item.add_marker(allure.severity(level))


@pytest.fixture(autouse=True)
def _allure_env_tag(pytestconfig):
    """Tag each test with the environment, so reports from several envs stay clear."""
    allure.dynamic.tag(f"env:{pytestconfig.settings.env}")


def pytest_sessionfinish(session):
    """Write environment.properties and categories.json into allure-results.
    Only the main process does it (pytest-xdist workers have `workerinput`)."""
    config = session.config
    results_dir = config.getoption("allure_report_dir", default=None)
    if not results_dir or hasattr(config, "workerinput"):
        return
    results = Path(results_dir)
    results.mkdir(parents=True, exist_ok=True)

    s = config.settings
    props = {
        "Environment": s.env,
        "Base.URL": s.base_url,
        "Python": platform.python_version(),
        "pytest": pytest.__version__,
        "OS": f"{platform.system()} {platform.release()}",
        "Run.by": "GitHub Actions" if os.getenv("GITHUB_ACTIONS") else "local",
    }
    if os.getenv("GITHUB_SHA"):
        props["Commit"] = os.environ["GITHUB_SHA"][:7]
    (results / "environment.properties").write_text(
        "\n".join(f"{k}={v}" for k, v in props.items()) + "\n", encoding="utf-8"
    )

    shutil.copy(ALLURE_DIR / "categories.json", results / "categories.json")
