"""Reusable checks. Tests never use bare `assert`: every check lives here,
takes a required keyword `message` with a short description of what is
checked ("Check status code"). The message names the Allure step and starts
the failure text, followed by what was expected and what came back.
Request and response details are attached to the same Allure test by the
HTTP client.

  assert_equal          - any equality: status code, message, field, whole model
  assert_in             - value is one of the allowed ones (codes, ranges, enums)
  assert_contains       - collection / headers contain an item
  assert_starts_with    - string prefix
  assert_all_in         - every value of a collection is allowed
  assert_not_empty      - collection has items
  assert_model          - body matches a pydantic model; returns the model
  assert_json           - body is JSON of the given type; returns it
  assert_mapping_types  - keys and values of a mapping have given types
  assert_timezone_aware - date-time carries a time zone
"""
import json
from collections.abc import Collection, Iterable, Mapping
from datetime import datetime
from enum import Enum
from typing import Any, TypeVar

import allure
import requests
from pydantic import BaseModel, ValidationError

M = TypeVar("M", bound=BaseModel)
T = TypeVar("T")

MAX_SHOWN = 500


def _dump(value: Any) -> str:
    if isinstance(value, BaseModel):
        value = value.model_dump(by_alias=True, mode="json")
    return json.dumps(value, indent=2, ensure_ascii=False, default=str)


def _short(value: Any) -> str:
    if isinstance(value, Enum):
        value = value.value
    text = repr(value)
    return text if len(text) <= MAX_SHOWN else text[:MAX_SHOWN] + "..."


# ---------- universal ----------

def assert_equal(actual: Any, expected: Any, *, message: str) -> None:
    """The one equality check for everything:
        assert_equal(response.status_code, 200, message="Check status code")
        assert_equal(actual_pet, expected_pet, message="Check pet")  # models: field diff
    """
    if isinstance(actual, BaseModel) and isinstance(expected, BaseModel):
        _assert_models_equal(actual, expected, message)
        return
    with allure.step(f"{message} (expected {_short(expected)})"):
        assert actual == expected, f"{message}: expected {_short(expected)}, got {_short(actual)}"


def _assert_models_equal(actual: BaseModel, expected: BaseModel, message: str) -> None:
    what = type(expected).__name__
    with allure.step(message):
        got = actual.model_dump()
        want = expected.model_dump()
        diff = {k: {"expected": want.get(k), "actual": got.get(k)}
                for k in sorted(want.keys() | got.keys()) if want.get(k) != got.get(k)}
        if diff:
            allure.attach(_dump(expected), name=f"expected {what}", attachment_type=allure.attachment_type.JSON)
            allure.attach(_dump(actual), name=f"actual {what}", attachment_type=allure.attachment_type.JSON)
        assert not diff, f"{message}: {what} differs in fields:\n{_dump(diff)}"


def assert_in(actual: Any, allowed: Collection, *, message: str, reason: str = "") -> None:
    """assert_in(response.status_code, range(400, 500), message="Check status code is 4xx")
    `reason` explains a loose check, e.g. where the server and the spec disagree."""
    title = f"{message} (expected one of {_short(allowed)}" + (f"; {reason})" if reason else ")")
    with allure.step(title):
        assert actual in allowed, f"{message}: expected one of {_short(allowed)}, got {_short(actual)}"


def assert_contains(container: Collection, item: Any, *, message: str) -> None:
    """assert_contains(response.headers, "X-Rate-Limit", message="Check rate limit header")"""
    with allure.step(f"{message} (expected {_short(item)})"):
        assert item in container, f"{message}: {_short(item)} not found among {len(container)} items"


def assert_starts_with(actual: str | None, prefix: str, *, message: str) -> None:
    with allure.step(f"{message} (expected prefix {prefix!r})"):
        assert isinstance(actual, str) and actual.startswith(prefix), (
            f"{message}: expected to start with {prefix!r}, got {_short(actual)}"
        )


def assert_all_in(values: Iterable, allowed: Collection, *, message: str) -> None:
    """Every value is allowed:
    assert_all_in([p["status"] for p in pets], {"sold"}, message="Check pet statuses")"""
    values = list(values)
    with allure.step(f"{message} (allowed {_short(sorted(map(str, allowed)))})"):
        wrong = [v for v in values if v not in allowed]
        assert not wrong, (
            f"{message}: {len(wrong)} of {len(values)} not in {_short(allowed)}: {_short(wrong[:10])}"
        )


def assert_not_empty(collection: Collection, *, message: str) -> None:
    with allure.step(message):
        assert len(collection) > 0, f"{message}: collection is empty"


# ---------- response body ----------

def _json(response: requests.Response) -> Any:
    try:
        return response.json()
    except ValueError:
        raise AssertionError(
            f"{response.request.method} {response.request.url}: response is not JSON: "
            f"{response.text[:MAX_SHOWN]}"
        ) from None


def assert_model(response: requests.Response, model: type[M], *, message: str) -> M:
    """Contract check: the body matches the pydantic model. Returns the parsed model."""
    with allure.step(message):
        try:
            return model.model_validate(_json(response))
        except ValidationError as err:
            raise AssertionError(f"{message}: response does not match {model.__name__}:\n{err}") from None


def assert_json(response: requests.Response, json_type: type[T], *, message: str) -> T:
    """assert_json(response, list, message="Check found pets"). Returns the body."""
    kind = {list: "array", dict: "object"}.get(json_type, json_type.__name__)
    with allure.step(message):
        body = _json(response)
        assert isinstance(body, json_type), f"{message}: expected a JSON {kind}, got {type(body).__name__}"
        return body


# ---------- types ----------

def assert_mapping_types(mapping: Mapping, key_type: type, value_type: type,
                         *, message: str, min_value: Any = None) -> None:
    with allure.step(message):
        wrong = {k: v for k, v in mapping.items()
                 if not isinstance(k, key_type) or not isinstance(v, value_type)
                 or (min_value is not None and v < min_value)}
        assert not wrong, (
            f"{message}: expected {key_type.__name__} -> {value_type.__name__}"
            + (f" >= {min_value}" if min_value is not None else "")
            + f", unexpected entries {_short(dict(list(wrong.items())[:10]))}"
        )


def assert_timezone_aware(value: datetime | None, *, message: str) -> None:
    with allure.step(message):
        assert isinstance(value, datetime), f"{message}: expected a date-time, got {_short(value)}"
        assert value.tzinfo is not None, f"{message}: no time zone in {value}"
