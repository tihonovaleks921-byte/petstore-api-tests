import allure
import pytest

from data.factories import build_pet
from models import ApiResponse, Pet, PetStatus
from utils.assertions import assert_equal, assert_model

pytestmark = [pytest.mark.pet, allure.feature("Pet")]


@allure.story("Create")
@allure.title("Создание питомца возвращает созданного питомца")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.smoke
def test_create_pet_returns_created_pet(pet_api, cleanup):
    with allure.step("Подготовить питомца"):
        pet = build_pet()
        cleanup.append(lambda: pet_api.delete(pet.id))

    response = pet_api.create(pet)

    assert_equal(response.status_code, 200, "Status code")
    assert_equal(assert_model(response, Pet), pet)


@allure.story("Create")
@allure.title("Создание питомца только с обязательными полями")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.regression
def test_create_pet_with_required_fields_only(pet_api, cleanup):
    with allure.step("Подготовить питомца без необязательных полей"):
        pet = Pet(id=build_pet().id, name="minimal-pet", photoUrls=[])
        cleanup.append(lambda: pet_api.delete(pet.id))

    response = pet_api.create(pet)

    assert_equal(response.status_code, 200, "Status code")
    body = assert_model(response, Pet)
    assert_equal(body.id, pet.id, "Pet id")
    assert_equal(body.name, pet.name, "Pet name")
    assert_equal(body.photo_urls, [], "Pet photoUrls")


@allure.story("Read")
@allure.title("Получение питомца по id")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.smoke
def test_get_pet_by_id(pet_api, created_pet, wait):
    response = wait(lambda: pet_api.get(created_pet.id), 200)

    assert_equal(response.status_code, 200, "Status code")
    assert_equal(assert_model(response, Pet), created_pet)


@allure.story("Update")
@allure.title("Обновление имени и статуса питомца: {param_id}")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.regression
@pytest.mark.parametrize("new_status", [PetStatus.PENDING, PetStatus.SOLD], ids=lambda s: s.value)
def test_update_pet_name_and_status(pet_api, created_pet, wait_for, new_status):
    with allure.step(f"Подготовить изменения: имя с суффиксом -upd, статус {new_status.value}"):
        updated = created_pet.model_copy(update={"name": f"{created_pet.name}-upd", "status": new_status})

    response = pet_api.update(updated)

    assert_equal(response.status_code, 200, "Status code")
    assert_equal(assert_model(response, Pet), updated)

    with allure.step("Дождаться, пока изменения станут видны при чтении"):
        read_back = wait_for(
            lambda: pet_api.get(created_pet.id),
            lambda r: r.status_code == 200 and r.json().get("status") == new_status.value,
        )
    assert_equal(read_back.status_code, 200, "Status code")
    assert_equal(assert_model(read_back, Pet), updated)


@allure.story("Update")
@allure.title("Обновление питомца через form-data")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.regression
def test_update_pet_with_form_data(pet_api, created_pet, wait, wait_for):
    response = wait(
        lambda: pet_api.update_with_form(created_pet.id, name="form-name", status=PetStatus.SOLD),
        200,
    )

    assert_equal(response.status_code, 200, "Status code")
    assert_equal(assert_model(response, ApiResponse).message, str(created_pet.id), "Message")

    with allure.step("Дождаться, пока новое имя станет видно при чтении"):
        read_back = wait_for(
            lambda: pet_api.get(created_pet.id),
            lambda r: r.status_code == 200 and r.json().get("name") == "form-name",
        )
    assert_equal(read_back.status_code, 200, "Status code")
    pet = assert_model(read_back, Pet)
    assert_equal(pet.name, "form-name", "Pet name")
    assert_equal(pet.status, PetStatus.SOLD, "Pet status")


@allure.story("Delete")
@allure.title("Удаление питомца")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.smoke
def test_delete_pet(pet_api, created_pet, wait):
    response = wait(lambda: pet_api.delete(created_pet.id), 200)

    assert_equal(response.status_code, 200, "Status code")
    assert_equal(assert_model(response, ApiResponse).message, str(created_pet.id), "Message")

    with allure.step("Убедиться, что питомец больше не находится"):
        read_back = wait(lambda: pet_api.get(created_pet.id), 404)
    assert_equal(read_back.status_code, 404, "Status code")
