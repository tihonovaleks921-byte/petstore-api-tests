import allure
import pytest

from data.factories import build_pet
from models import PetStatus
from utils.assertions import assert_status

pytestmark = [pytest.mark.pet, allure.feature("Pet"), allure.story("Find by status")]


@pytest.mark.smoke
@pytest.mark.parametrize("status", list(PetStatus), ids=lambda s: s.value)
def test_find_by_status_returns_only_requested_status(pet_api, status):
    response = pet_api.find_by_status(status)

    assert_status(response, 200)
    pets = response.json()
    assert isinstance(pets, list)
    # Only the status is checked: the shared demo database contains other
    # people's records, some of which do not follow the schema.
    wrong = [p.get("id") for p in pets if p.get("status") != status.value]
    assert not wrong, f"Pets with a status other than {status.value}: {wrong[:10]}"


@pytest.mark.regression
def test_created_pet_is_found_by_its_status(pet_api, wait_for, cleanup):
    pet = build_pet(status=PetStatus.PENDING)
    cleanup.append(lambda: pet_api.delete(pet.id))
    assert_status(pet_api.create(pet), 200)

    def contains_pet(response):
        return response.status_code == 200 and pet.id in {p.get("id") for p in response.json()}

    response = wait_for(lambda: pet_api.find_by_status(PetStatus.PENDING), contains_pet)

    assert_status(response, 200)
    assert contains_pet(response), f"Pet {pet.id} not found among pending pets"


@pytest.mark.regression
def test_find_by_several_statuses(pet_api):
    response = pet_api.find_by_status(PetStatus.PENDING, PetStatus.SOLD)

    assert_status(response, 200)
    statuses = {p.get("status") for p in response.json()}
    assert statuses <= {"pending", "sold"}
