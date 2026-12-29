import allure
import pytest

from data.factories import build_pet
from models import PetStatus
from tests.markers import PET, REGRESSION, SMOKE, module_marks
from utils.assertions import assert_all_in, assert_contains, assert_equal, assert_json

pytestmark = module_marks(PET, story="Find by status")


@allure.title("Поиск по статусу возвращает только этот статус: {param_id}")
@SMOKE
@pytest.mark.parametrize("status", list(PetStatus), ids=lambda s: s.value)
def test_find_by_status_returns_only_requested_status(pet_api, status):
    response = pet_api.find_by_status(status)

    assert_equal(response.status_code, 200, message="Check status code")
    # Only the status is checked: the shared demo database contains other
    # people's records, some of which do not follow the schema.
    pets = assert_json(response, list, message="Check response is a JSON array")
    assert_all_in([p.get("status") for p in pets], {status.value}, message="Check statuses of found pets")


@allure.title("Созданный питомец находится по своему статусу")
@REGRESSION
def test_created_pet_is_found_by_its_status(pet_api, wait_for, cleanup):
    with allure.step("Создать питомца со статусом pending"):
        pet = build_pet(status=PetStatus.PENDING)
        cleanup.append(lambda: pet_api.delete(pet.id))
        assert_equal(pet_api.create(pet).status_code, 200, message="Check status code")

    with allure.step("Искать pending-питомцев, пока созданный не появится в выдаче"):
        response = wait_for(
            lambda: pet_api.find_by_status(PetStatus.PENDING),
            lambda r: r.status_code == 200 and pet.id in {p.get("id") for p in r.json()},
        )

    assert_equal(response.status_code, 200, message="Check status code")
    pets = assert_json(response, list, message="Check response is a JSON array")
    assert_contains([p.get("id") for p in pets], pet.id, message="Check ids of pending pets")


@allure.title("Поиск сразу по нескольким статусам")
@REGRESSION
def test_find_by_several_statuses(pet_api):
    response = pet_api.find_by_status(PetStatus.PENDING, PetStatus.SOLD)

    assert_equal(response.status_code, 200, message="Check status code")
    pets = assert_json(response, list, message="Check response is a JSON array")
    statuses = [p.get("status") for p in pets]
    assert_all_in(statuses, {"pending", "sold"}, message="Check statuses of found pets")
