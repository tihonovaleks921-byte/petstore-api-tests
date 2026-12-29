import allure
import pytest

from data.factories import unique_id
from models import ApiResponse
from utils.assertions import assert_equal, assert_in, assert_model

pytestmark = [pytest.mark.pet, pytest.mark.negative, allure.feature("Pet"), allure.story("Negative")]


@allure.title("Запрос несуществующего питомца возвращает 404")
@allure.severity(allure.severity_level.MINOR)
def test_get_nonexistent_pet_returns_404(pet_api):
    with allure.step("Взять id, которого нет на сервере"):
        pet_id = unique_id()

    response = pet_api.get(pet_id)

    assert_equal(response.status_code, 404, "Status code")
    assert_equal(assert_model(response, ApiResponse).message, "Pet not found", "Message")


@allure.title("Нечисловой id питомца отклоняется: {bad_id}")
@allure.severity(allure.severity_level.MINOR)
@pytest.mark.parametrize("bad_id", ["abc", "1.5", "-"], ids=["letters", "float", "dash"])
def test_get_pet_with_non_numeric_id_is_rejected(pet_api, bad_id):
    response = pet_api.get(bad_id)

    assert_in(response.status_code, (400, 404), "Status code", reason="spec says 400, the demo server answers 404")


@allure.title("Удаление несуществующего питомца возвращает 404")
@allure.severity(allure.severity_level.MINOR)
def test_delete_nonexistent_pet_returns_404(pet_api):
    with allure.step("Взять id, которого нет на сервере"):
        pet_id = unique_id()

    response = pet_api.delete(pet_id)

    assert_equal(response.status_code, 404, "Status code")


@allure.title("Создание питомца с битым телом отклоняется: {body}")
@allure.severity(allure.severity_level.MINOR)
@pytest.mark.parametrize(
    "body",
    ['{"id": 1, "name": "broken"', "not json at all"],
    ids=["truncated-json", "plain-text"],
)
def test_create_pet_with_malformed_body_is_rejected(pet_api, body):
    response = pet_api.create_raw(body)

    assert_in(response.status_code, range(400, 500), "Status code")
