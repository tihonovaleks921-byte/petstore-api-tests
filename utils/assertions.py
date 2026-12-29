"""Reusable checks. Tests never use bare `assert`: every check lives here,
is shown as an Allure step and fails with a message that says what was
expected, what came back and for which request.

Groups:
  response  - check_status, check_status_in, check_client_error, check_headers
  body      - check_model, check_json_list, check_json_object, check_message,
              check_message_starts_with
  values    - check_equal, check_models_equal, check_fields, check_timezone_aware
  collections - check_not_empty, check_contains_id, check_all_have_field,
              check_mapping_types
"""
import json
from collections.abc import Collection, Iterable, Mapping
from datetime import datetime
from typing import Any, TypeVar

import allure
import requests
from pydantic import BaseModel, ValidationError

from models import ApiResponse

M = TypeVar("M", bound=BaseModel)

MAX_BODY = 500


def _where(response: requests.Response) -> str:
    return f"{response.request.method} {response.request.url}"


def _body(response: requests.Response) -> str:
    return response.text[:MAX_BODY]


def _dump(value: Any) -> str:
    if isinstance(value, BaseModel):
        value = value.model_dump(by_alias=True, mode="json")
    return json.dumps(value, indent=2, ensure_ascii=False, default=str)


# ---------- response ----------

def check_status(response: requests.Response, expected: int) -> None:
    with allure.step(f"Status code is {expected}"):
        assert response.status_code == expected, (
            f"{_where(response)}: expected {expected}, got {response.status_code}. "
            f"Body: {_body(response)}"
        )


def check_status_in(response: requests.Response, allowed: Iterable[int], reason: str = "") -> None:
    """For places where the spec and the server disagree: `reason` says why."""
    allowed = tuple(allowed)
    title = f"Status code is one of {allowed}" + (f" ({reason})" if reason else "")
    with allure.step(title):
        assert response.status_code in allowed, (
            f"{_where(response)}: expected one of {allowed}, got {response.status_code}. "
            f"Body: {_body(response)}"
        )


def check_client_error(response: requests.Response) -> None:
    with allure.step("Status code is a client error (4xx)"):
        assert 400 <= response.status_code < 500, (
            f"{_where(response)}: expected a 4xx client error, got {response.status_code}. "
            f"Body: {_body(response)}"
        )


def check_headers(response: requests.Response, *names: str) -> None:
    with allure.step(f"Response has headers {', '.join(names)}"):
        missing = [n for n in names if n not in response.headers]
        assert not missing, (
            f"{_where(response)}: missing headers {missing}. "
            f"Got: {sorted(response.headers)}"
        )


# ---------- body ----------

def _json(response: requests.Response) -> Any:
    try:
        return response.json()
    except ValueError:
        raise AssertionError(f"{_where(response)}: response is not JSON: {_body(response)}") from None


def check_model(response: requests.Response, model: type[M]) -> M:
    """Contract check: the body matches the pydantic model. Returns the parsed model."""
    with allure.step(f"Body matches {model.__name__} schema"):
        try:
            return model.model_validate(_json(response))
        except ValidationError as err:
            raise AssertionError(
                f"{_where(response)}: response does not match {model.__name__}:\n{err}"
            ) from None


def check_json_list(response: requests.Response) -> list:
    with allure.step("Body is a JSON array"):
        body = _json(response)
        assert isinstance(body, list), f"{_where(response)}: expected a JSON array, got {type(body).__name__}"
        return body


def check_json_object(response: requests.Response) -> dict:
    with allure.step("Body is a JSON object"):
        body = _json(response)
        assert isinstance(body, dict), f"{_where(response)}: expected a JSON object, got {type(body).__name__}"
        return body


def check_message(response: requests.Response, expected: str) -> None:
    """Petstore answers many calls with {"code", "type", "message"}."""
    with allure.step(f"Message is {expected!r}"):
        message = check_model(response, ApiResponse).message
        assert message == expected, f"{_where(response)}: expected message {expected!r}, got {message!r}"


def check_message_starts_with(response: requests.Response, prefix: str) -> None:
    with allure.step(f"Message starts with {prefix!r}"):
        message = check_model(response, ApiResponse).message or ""
        assert message.startswith(prefix), (
            f"{_where(response)}: expected message starting with {prefix!r}, got {message!r}"
        )


# ---------- values ----------

def check_equal(actual: Any, expected: Any, what: str) -> None:
    with allure.step(f"{what} is {expected!r}"):
        assert actual == expected, f"{what}: expected {expected!r}, got {actual!r}"


def check_models_equal(actual: BaseModel, expected: BaseModel, exclude: set[str] | None = None) -> None:
    """Field-by-field comparison of two models; the message lists only differing fields."""
    name = type(expected).__name__
    with allure.step(f"{name} equals expected" + (f" (ignoring {sorted(exclude)})" if exclude else "")):
        got = actual.model_dump(exclude=exclude)
        want = expected.model_dump(exclude=exclude)
        diff = {k: {"expected": want.get(k), "actual": got.get(k)}
                for k in want.keys() | got.keys() if want.get(k) != got.get(k)}
        if diff:
            allure.attach(_dump(expected), name=f"expected {name}", attachment_type=allure.attachment_type.JSON)
            allure.attach(_dump(actual), name=f"actual {name}", attachment_type=allure.attachment_type.JSON)
        assert not diff, f"{name} differs in fields:\n{_dump(diff)}"


def check_fields(obj: BaseModel, **expected: Any) -> None:
    """Check a few attributes of a model: check_fields(pet, name="x", status=PetStatus.SOLD)."""
    name = type(obj).__name__
    with allure.step(f"{name} has {', '.join(f'{k}={v!r}' for k, v in expected.items())}"):
        diff = {k: {"expected": v, "actual": getattr(obj, k, "<missing>")}
                for k, v in expected.items() if getattr(obj, k, "<missing>") != v}
        assert not diff, f"{name} differs in fields:\n{_dump(diff)}"


def check_timezone_aware(value: datetime | None, what: str) -> None:
    with allure.step(f"{what} is a date-time with a time zone"):
        assert value is not None, f"{what} is missing"
        assert value.tzinfo is not None, f"{what} has no time zone: {value}"


# ---------- collections ----------

def check_not_empty(collection: Collection, what: str) -> None:
    with allure.step(f"{what} is not empty"):
        assert len(collection) > 0, f"{what} is empty"


def check_contains_id(items: Iterable[Mapping], item_id: Any, what: str) -> None:
    with allure.step(f"{what} contains id {item_id}"):
        ids = {i.get("id") for i in items}
        assert item_id in ids, f"{what}: id {item_id} not found among {len(ids)} items"


def check_all_have_field(items: Iterable[Mapping], field: str, allowed: Collection, what: str) -> None:
    """Every item's `field` is one of `allowed` (e.g. every pet has the requested status)."""
    with allure.step(f"Every item in {what} has {field} in {sorted(map(str, allowed))}"):
        wrong = [i.get("id") for i in items if i.get(field) not in allowed]
        assert not wrong, f"{what}: {len(wrong)} items with {field} not in {list(allowed)}, ids: {wrong[:10]}"


def check_mapping_types(mapping: Mapping, key_type: type, value_type: type, what: str,
                        min_value: Any = None) -> None:
    title = f"{what}: keys are {key_type.__name__}, values are {value_type.__name__}"
    if min_value is not None:
        title += f" >= {min_value}"
    with allure.step(title):
        wrong = {k: v for k, v in mapping.items()
                 if not isinstance(k, key_type) or not isinstance(v, value_type)
                 or (min_value is not None and v < min_value)}
        assert not wrong, f"{what}: unexpected entries {dict(list(wrong.items())[:10])}"
