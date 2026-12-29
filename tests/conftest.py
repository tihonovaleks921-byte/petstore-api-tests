import logging
import os
import platform
from pathlib import Path
from typing import Iterator

import allure
import pytest
import requests

from api import PetApi, StoreApi, UserApi
from core.config import ROOT, Settings, load_settings, resolve_env_name
from core.http_client import HttpClient
from data.factories import build_order, build_pet, build_user
from models import Order, Pet, User
from utils.assertions import assert_status
from utils.waiters import wait_for_status, wait_until

logger = logging.getLogger("fixtures")


# ---------- environment ----------

@pytest.fixture(scope="session")
def env_name(pytestconfig) -> str:
    """Name of the environment: --env option, else ENV variable, else 'demo'."""
    return resolve_env_name(pytestconfig.getoption("--env"))


@pytest.fixture(scope="session")
def settings(env_name) -> Settings:
    """Settings of the chosen environment, read from config/envs/<env>.env,
    a local .env and process variables (see core/config.py)."""
    try:
        loaded = load_settings(env_name)
    except ValueError as err:
        pytest.exit(str(err), returncode=pytest.ExitCode.USAGE_ERROR)
    logger.info("Environment %s -> %s", loaded.env, loaded.base_url)
    return loaded


@pytest.fixture(scope="session", autouse=True)
def http_log_level(settings) -> Iterator[None]:
    """LOG_LEVEL of the environment controls how much HTTP traffic is logged."""
    http_logger = logging.getLogger("http")
    previous = http_logger.level
    http_logger.setLevel(settings.log_level)
    yield
    http_logger.setLevel(previous)


@pytest.fixture(scope="session", autouse=True)
def allure_environment(pytestconfig, settings) -> None:
    """Environment block and failure categories of the Allure report.
    Every pytest-xdist worker writes the same content; os.replace keeps it atomic."""
    results_dir = pytestconfig.getoption("allure_report_dir", default=None)
    if not results_dir:
        return
    results = Path(results_dir)
    results.mkdir(parents=True, exist_ok=True)

    props = {
        "Environment": settings.env,
        "Base.URL": settings.base_url,
        "Python": platform.python_version(),
        "pytest": pytest.__version__,
        "OS": f"{platform.system()} {platform.release()}",
        "Run.by": "GitHub Actions" if os.getenv("GITHUB_ACTIONS") else "local",
    }
    if os.getenv("GITHUB_SHA"):
        props["Commit"] = os.environ["GITHUB_SHA"][:7]
    _write_atomic(results / "environment.properties",
                  "\n".join(f"{k}={v}" for k, v in props.items()) + "\n")
    _write_atomic(results / "categories.json",
                  (ROOT / "allure" / "categories.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session", autouse=True)
def api_is_reachable(http, settings) -> None:
    """Preflight: stop the whole run with one clear message if the API is down,
    instead of 38 identical failures."""
    try:
        response = http.get("/store/inventory")
    except requests.RequestException as err:
        pytest.exit(f"{settings.base_url} is unreachable ({settings.env}): {err}",
                    returncode=pytest.ExitCode.INTERNAL_ERROR)
    if response.status_code != 200:
        pytest.exit(f"{settings.base_url} answered {response.status_code} to the preflight "
                    f"request ({settings.env})", returncode=pytest.ExitCode.INTERNAL_ERROR)


@pytest.fixture(autouse=True)
def allure_labels(request, env_name) -> None:
    """Per-test Allure labels: environment tag and severity from markers
    (smoke = critical, negative = minor, the rest normal)."""
    allure.dynamic.tag(f"env:{env_name}")
    if request.node.get_closest_marker("smoke"):
        allure.dynamic.severity(allure.severity_level.CRITICAL)
    elif request.node.get_closest_marker("negative"):
        allure.dynamic.severity(allure.severity_level.MINOR)
    else:
        allure.dynamic.severity(allure.severity_level.NORMAL)


def _write_atomic(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + f".{os.getpid()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


# ---------- clients ----------

@pytest.fixture(scope="session")
def http(settings) -> Iterator[HttpClient]:
    client = HttpClient(
        base_url=settings.base_url,
        timeout=settings.request_timeout,
        headers={"api_key": settings.api_key},
    )
    yield client
    client.close()


@pytest.fixture(scope="session")
def pet_api(http) -> PetApi:
    return PetApi(http)


@pytest.fixture(scope="session")
def store_api(http) -> StoreApi:
    return StoreApi(http)


@pytest.fixture(scope="session")
def user_api(http) -> UserApi:
    return UserApi(http)


@pytest.fixture(scope="session")
def wait(settings):
    """wait(call, expected_status) with the timeout from settings."""
    def _wait(call, expected: int):
        return wait_for_status(call, expected, timeout=settings.consistency_timeout)
    return _wait


@pytest.fixture(scope="session")
def wait_for(settings):
    """wait_for(call, condition) with the timeout from settings."""
    def _wait_for(call, condition):
        return wait_until(call, condition, timeout=settings.consistency_timeout)
    return _wait_for


@pytest.fixture
def cleanup() -> Iterator[list]:
    """Tests append zero-argument delete calls; they run after the test,
    whether it passed or failed."""
    calls: list = []
    yield calls
    for call in reversed(calls):
        try:
            call()
        except Exception as err:  # cleanup must never hide the test result
            logger.warning("Cleanup call failed: %s", err)


# ---------- data with cleanup ----------

@pytest.fixture
def created_pet(pet_api, wait) -> Iterator[Pet]:
    """A pet that exists on the server; removed after the test."""
    pet = build_pet()
    assert_status(pet_api.create(pet), 200)
    wait(lambda: pet_api.get(pet.id), 200)
    yield pet
    _cleanup("pet", pet.id, lambda: pet_api.delete(pet.id))


@pytest.fixture
def created_order(store_api, created_pet, wait) -> Iterator[Order]:
    order = build_order(pet_id=created_pet.id)
    assert_status(store_api.place_order(order), 200)
    wait(lambda: store_api.get_order(order.id), 200)
    yield order
    _cleanup("order", order.id, lambda: store_api.delete_order(order.id))


@pytest.fixture
def created_user(user_api, wait) -> Iterator[User]:
    user = build_user()
    assert_status(user_api.create(user), 200)
    wait(lambda: user_api.get(user.username), 200)
    yield user
    _cleanup("user", user.username, lambda: user_api.delete(user.username))


def _cleanup(kind: str, key, delete_call) -> None:
    # 404 is fine here: the test may have deleted the object itself.
    response = delete_call()
    if response.status_code not in (200, 404):
        logger.warning("Cleanup of %s %s returned %s", kind, key, response.status_code)
