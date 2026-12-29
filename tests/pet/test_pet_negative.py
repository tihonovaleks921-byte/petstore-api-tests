import allure
import pytest

from data.factories import unique_id
from models import ApiResponse
from tests.markers import NEGATIVE, PET, module_marks
from utils.assertions import assert_equal, assert_in, assert_model

pytestmark = module_marks(PET, NEGATIVE, story="Negative")


@allure.title("Запрос несуществующего питомца возвращает 404")
def test_get_nonexistent_pet_returns_404(pet_api):
    with allure.step("Взять id, которого нет на сервере"):
        pet_id = unique_id()

    response = pet_api.get(pet_id)

    assert_equal(response.status_code, 404, message="Check status code")
    api_response = assert_model(response, ApiResponse, message="Check response matches ApiResponse schema")
    assert_equal(api_response.message, "Pet not found", message="Check response message")


@allure.title("Нечисловой id питомца отклоняется: {bad_id}")
@pytest.mark.parametrize("bad_id", ["abc", "1.5", "-"], ids=["letters", "float", "dash"])
def test_get_pet_with_non_numeric_id_is_rejected(pet_api, bad_id):
    response = pet_api.get(bad_id)

    assert_in(
        response.status_code, (400, 404),
        message="Check status code for invalid pet id",
        reason="spec says 400, the demo server answers 404",
    )


@allure.title("Удаление несуществующего питомца возвращает 404")
def test_delete_nonexistent_pet_returns_404(pet_api):
    with allure.step("Взять id, которого нет на сервере"):
        pet_id = unique_id()

    response = pet_api.delete(pet_id)

    assert_equal(response.status_code, 404, message="Check status code")


@allure.title("Создание питомца с битым телом отклоняется: {body}")
@pytest.mark.parametrize(
    "body",
    ['{"id": 1, "name": "broken"', "not json at all"],
    ids=["truncated-json", "plain-text"],
)
def test_create_pet_with_malformed_body_is_rejected(pet_api, body):
    response = pet_api.create_raw(body)

    assert_in(response.status_code, range(400, 500), message="Check status code is a client error")
