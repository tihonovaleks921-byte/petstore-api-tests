import allure
import pytest

from data.factories import build_pet
from models import ApiResponse, Pet, PetStatus
from utils.assertions import assert_status, parse_as

pytestmark = [pytest.mark.pet, allure.feature("Pet")]


@allure.story("Create")
@pytest.mark.smoke
def test_create_pet_returns_created_pet(pet_api, cleanup):
    pet = build_pet()
    cleanup.append(lambda: pet_api.delete(pet.id))

    response = pet_api.create(pet)

    assert_status(response, 200)
    assert parse_as(response, Pet) == pet


@allure.story("Create")
@pytest.mark.regression
def test_create_pet_with_required_fields_only(pet_api, cleanup):
    pet = Pet(id=build_pet().id, name="minimal-pet", photoUrls=[])
    cleanup.append(lambda: pet_api.delete(pet.id))

    response = pet_api.create(pet)

    assert_status(response, 200)
    body = parse_as(response, Pet)
    assert (body.id, body.name, body.photo_urls) == (pet.id, pet.name, [])


@allure.story("Read")
@pytest.mark.smoke
def test_get_pet_by_id(pet_api, created_pet, wait):
    response = wait(lambda: pet_api.get(created_pet.id), 200)

    assert_status(response, 200)
    assert parse_as(response, Pet) == created_pet


@allure.story("Update")
@pytest.mark.regression
@pytest.mark.parametrize("new_status", [PetStatus.PENDING, PetStatus.SOLD])
def test_update_pet_name_and_status(pet_api, created_pet, wait_for, new_status):
    updated = created_pet.model_copy(update={"name": f"{created_pet.name}-upd", "status": new_status})

    response = pet_api.update(updated)

    assert_status(response, 200)
    assert parse_as(response, Pet) == updated

    # Retry until the update itself is visible, not just until the pet exists.
    read_back = wait_for(
        lambda: pet_api.get(created_pet.id),
        lambda r: r.status_code == 200 and r.json().get("status") == new_status.value,
    )
    assert_status(read_back, 200)
    assert parse_as(read_back, Pet) == updated


@allure.story("Update")
@pytest.mark.regression
def test_update_pet_with_form_data(pet_api, created_pet, wait, wait_for):
    response = wait(
        lambda: pet_api.update_with_form(created_pet.id, name="form-name", status=PetStatus.SOLD),
        200,
    )

    assert_status(response, 200)
    assert parse_as(response, ApiResponse).message == str(created_pet.id)

    read_back = wait_for(
        lambda: pet_api.get(created_pet.id),
        lambda r: r.status_code == 200 and r.json().get("name") == "form-name",
    )
    pet = parse_as(read_back, Pet)
    assert (pet.name, pet.status) == ("form-name", PetStatus.SOLD)


@allure.story("Delete")
@pytest.mark.smoke
def test_delete_pet(pet_api, created_pet, wait):
    response = wait(lambda: pet_api.delete(created_pet.id), 200)

    assert_status(response, 200)
    assert parse_as(response, ApiResponse).message == str(created_pet.id)
    assert_status(wait(lambda: pet_api.get(created_pet.id), 404), 404)
