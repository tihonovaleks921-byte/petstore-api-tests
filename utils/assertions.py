from typing import TypeVar

import requests
from pydantic import BaseModel, ValidationError

M = TypeVar("M", bound=BaseModel)


def assert_status(response: requests.Response, expected: int) -> None:
    assert response.status_code == expected, (
        f"{response.request.method} {response.request.url}: expected {expected}, "
        f"got {response.status_code}. Body: {response.text[:500]}"
    )


def parse_as(response: requests.Response, model: type[M]) -> M:
    """Validate the JSON body against a pydantic model (contract check)."""
    try:
        return model.model_validate(response.json())
    except ValueError as err:
        if isinstance(err, ValidationError):
            raise AssertionError(f"Response does not match {model.__name__}:\n{err}") from None
        raise AssertionError(f"Response is not JSON: {response.text[:500]}") from None
