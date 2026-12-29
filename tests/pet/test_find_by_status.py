import allure
import pytest

from data.factories import build_pet
from models import PetStatus
from utils.assertions import check_all_have_field, check_contains_id, check_json_list, check_status

pytestmark = [pytest.mark.pet, allure.feature("Pet"), allure.story("Find by status")]


@allure.title("Поиск по статусу возвращает только этот статус: {param_id}")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.smoke
@pytest.mark.parametrize("status", list(PetStatus), ids=lambda s: s.value)
def test_find_by_status_returns_only_requested_status(pet_api, status):
    response = pet_api.find_by_status(status)

    check_status(response, 200)
    # Only the status is checked: the shared demo database contains other
    # people's records, some of which do not follow the schema.
    check_all_have_field(check_json_list(response), "status", {status.value}, "found pets")


@allure.title("Созданный питомец находится по своему статусу")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.regression
def test_created_pet_is_found_by_its_status(pet_api, wait_for, cleanup):
    with allure.step("Создать питомца со статусом pending"):
        pet = build_pet(status=PetStatus.PENDING)
        cleanup.append(lambda: pet_api.delete(pet.id))
        check_status(pet_api.create(pet), 200)

    with allure.step("Искать pending-питомцев, пока созданный не появится в выдаче"):
        response = wait_for(
            lambda: pet_api.find_by_status(PetStatus.PENDING),
            lambda r: r.status_code == 200 and pet.id in {p.get("id") for p in r.json()},
        )

    check_status(response, 200)
    check_contains_id(check_json_list(response), pet.id, "pending pets")


@allure.title("Поиск сразу по нескольким статусам")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.regression
def test_find_by_several_statuses(pet_api):
    response = pet_api.find_by_status(PetStatus.PENDING, PetStatus.SOLD)

    check_status(response, 200)
    check_all_have_field(check_json_list(response), "status", {"pending", "sold"}, "found pets")
