"""Project-level pytest hooks. They only declare the --env option, register the
markers from tests/markers.py and shape the report; everything that prepares the environment (settings, clients, Allure
environment info, data) is a fixture in tests/conftest.py."""

from core.config import DEFAULT_ENV, available_envs, resolve_env_name
from tests.markers import MARKERS


def pytest_addoption(parser):
    parser.addoption(
        "--env",
        action="store",
        default=None,
        choices=available_envs(),
        help=f"environment from config/envs/; default: ENV variable or {DEFAULT_ENV!r}",
    )

def pytest_configure(config):
    """Register markers from tests/markers.py: one source for names and descriptions."""
    for marker in MARKERS:
        config.addinivalue_line("markers", f"{marker.name}: {marker.description}")


def pytest_report_header(config):
    return f"Environment: {resolve_env_name(config.getoption('--env'))}"

def pytest_collection_modifyitems(config, items):
    """Readable Allure titles from function names, unless @allure.title is set.
    This has to happen at collection: allure-pytest sets the test name after
    fixtures run, so a fixture cannot change it."""
    for item in items:
        func = getattr(item, "function", None)
        if func is not None and not hasattr(func, "__allure_display_name__"):
            title = func.__name__.removeprefix("test_").replace("_", " ").capitalize()
            if hasattr(item, "callspec"):
                title += " [{param_id}]"
            func.__allure_display_name__ = title
