"""Reusable checks. Tests never use bare `assert`: every check lives here,
is shown as an Allure step and fails with a message that says what was
expected and what came back. Request and response details are attached to
the same Allure test by the HTTP client.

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

def assert_equal(actual: Any, expected: Any, what: str | None = None) -> None:
    """The one equality check for everything:
        assert_equal(response.status_code, 200, "Status code")
        assert_equal(pet.name, "Rex", "Pet name")
        assert_equal(actual_pet, expected_pet)   # models: field-by-field diff
    """
    if isinstance(actual, BaseModel) and isinstance(expected, BaseModel):
        _assert_models_equal(actual, expected, what or type(expected).__name__)
        return
    what = what or "Value"
    with allure.step(f"{what} == {_short(expected)}"):
        assert actual == expected, f"{what}: expected {_short(expected)}, got {_short(actual)}"


def _assert_models_equal(actual: BaseModel, expected: BaseModel, what: str) -> None:
    with allure.step(f"{what} equals expected"):
        got = actual.model_dump()
        want = expected.model_dump()
        diff = {k: {"expected": want.get(k), "actual": got.get(k)}
                for k in sorted(want.keys() | got.keys()) if want.get(k) != got.get(k)}
        if diff:
            allure.attach(_dump(expected), name=f"expected {what}", attachment_type=allure.attachment_type.JSON)
            allure.attach(_dump(actual), name=f"actual {what}", attachment_type=allure.attachment_type.JSON)
        assert not diff, f"{what} differs in fields:\n{_dump(diff)}"


def assert_in(actual: Any, allowed: Collection, what: str | None = None, reason: str = "") -> None:
    """assert_in(response.status_code, range(400, 500), "Status code")
    `reason` explains a loose check, e.g. where the server and the spec disagree."""
    what = what or "Value"
    title = f"{what} in {_short(allowed)}" + (f" ({reason})" if reason else "")
    with allure.step(title):
        assert actual in allowed, f"{what}: expected one of {_short(allowed)}, got {_short(actual)}"


def assert_contains(container: Collection, item: Any, what: str | None = None) -> None:
    """assert_contains(response.headers, "X-Rate-Limit", "Response headers")"""
    what = what or "Collection"
    with allure.step(f"{what} contains {_short(item)}"):
        assert item in container, f"{what}: {_short(item)} not found among {len(container)} items"


def assert_starts_with(actual: str | None, prefix: str, what: str | None = None) -> None:
    what = what or "Value"
    with allure.step(f"{what} starts with {prefix!r}"):
        assert isinstance(actual, str) and actual.startswith(prefix), (
            f"{what}: expected to start with {prefix!r}, got {_short(actual)}"
        )


def assert_all_in(values: Iterable, allowed: Collection, what: str | None = None) -> None:
    """Every value is allowed: assert_all_in([p["status"] for p in pets], {"sold"}, "Pet statuses")"""
    what = what or "Values"
    values = list(values)
    with allure.step(f"Every item of {what} in {_short(sorted(map(str, allowed)))}"):
        wrong = [v for v in values if v not in allowed]
        assert not wrong, f"{what}: {len(wrong)} of {len(values)} not in {_short(allowed)}: {_short(wrong[:10])}"


def assert_not_empty(collection: Collection, what: str | None = None) -> None:
    what = what or "Collection"
    with allure.step(f"{what} is not empty"):
        assert len(collection) > 0, f"{what} is empty"


# ---------- response body ----------

def _json(response: requests.Response) -> Any:
    try:
        return response.json()
    except ValueError:
        raise AssertionError(
            f"{response.request.method} {response.request.url}: response is not JSON: "
            f"{response.text[:MAX_SHOWN]}"
        ) from None


def assert_model(response: requests.Response, model: type[M]) -> M:
    """Contract check: the body matches the pydantic model. Returns the parsed model."""
    with allure.step(f"Body matches {model.__name__} schema"):
        try:
            return model.model_validate(_json(response))
        except ValidationError as err:
            raise AssertionError(f"Response does not match {model.__name__}:\n{err}") from None


def assert_json(response: requests.Response, json_type: type[T]) -> T:
    """assert_json(response, list) / assert_json(response, dict). Returns the body."""
    names = {list: "array", dict: "object"}
    with allure.step(f"Body is a JSON {names.get(json_type, json_type.__name__)}"):
        body = _json(response)
        assert isinstance(body, json_type), (
            f"Expected a JSON {names.get(json_type, json_type.__name__)}, got {type(body).__name__}"
        )
        return body


# ---------- types ----------

def assert_mapping_types(mapping: Mapping, key_type: type, value_type: type,
                         what: str | None = None, min_value: Any = None) -> None:
    what = what or "Mapping"
    title = f"{what}: keys are {key_type.__name__}, values are {value_type.__name__}"
    if min_value is not None:
        title += f" >= {min_value}"
    with allure.step(title):
        wrong = {k: v for k, v in mapping.items()
                 if not isinstance(k, key_type) or not isinstance(v, value_type)
                 or (min_value is not None and v < min_value)}
        assert not wrong, f"{what}: unexpected entries {_short(dict(list(wrong.items())[:10]))}"


def assert_timezone_aware(value: datetime | None, what: str | None = None) -> None:
    what = what or "Date-time"
    with allure.step(f"{what} has a time zone"):
        assert isinstance(value, datetime), f"{what}: expected a date-time, got {_short(value)}"
        assert value.tzinfo is not None, f"{what} has no time zone: {value}"
