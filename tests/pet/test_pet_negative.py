import allure
import pytest

from data.factories import unique_id
from models import ApiResponse
from utils.assertions import assert_status, parse_as

pytestmark = [pytest.mark.pet, pytest.mark.negative, allure.feature("Pet"), allure.story("Negative")]


def test_get_nonexistent_pet_returns_404(pet_api):
    response = pet_api.get(unique_id())

    assert_status(response, 404)
    assert parse_as(response, ApiResponse).message == "Pet not found"


@pytest.mark.parametrize("bad_id", ["abc", "1.5", "-"], ids=["letters", "float", "dash"])
def test_get_pet_with_non_numeric_id_is_rejected(pet_api, bad_id):
    response = pet_api.get(bad_id)

    # The spec documents 400 for an invalid ID; the demo server answers 404.
    assert response.status_code in (400, 404), response.text


def test_delete_nonexistent_pet_returns_404(pet_api):
    assert_status(pet_api.delete(unique_id()), 404)


@pytest.mark.parametrize(
    "body",
    ['{"id": 1, "name": "broken"', "not json at all"],
    ids=["truncated-json", "plain-text"],
)
def test_create_pet_with_malformed_body_is_rejected(pet_api, body):
    response = pet_api.create_raw(body)

    assert 400 <= response.status_code < 500, (
        f"Malformed body must be a client error, got {response.status_code}: {response.text}"
    )
