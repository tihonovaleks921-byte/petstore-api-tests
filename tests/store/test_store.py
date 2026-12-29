import allure
import pytest

from data.factories import build_order, unique_id
from models import ApiResponse, Order, OrderStatus
from utils.assertions import (
    assert_equal,
    assert_in,
    assert_json,
    assert_mapping_types,
    assert_model,
    assert_not_empty,
    assert_timezone_aware,
)

pytestmark = [pytest.mark.store, allure.feature("Store")]


@allure.story("Inventory")
@allure.title("Инвентарь: словарь статус -> количество")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.smoke
def test_inventory_is_map_of_status_to_count(store_api):
    response = store_api.inventory()

    assert_equal(response.status_code, 200, "Status code")
    inventory = assert_json(response, dict)
    assert_not_empty(inventory, "inventory")
    assert_mapping_types(inventory, str, int, "inventory", min_value=0)


@allure.story("Place order")
@allure.title("Оформление заказа со статусом {param_id}")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.smoke
@pytest.mark.parametrize("status", list(OrderStatus), ids=lambda s: s.value)
def test_place_order(store_api, created_pet, cleanup, status):
    with allure.step(f"Подготовить заказ на питомца {created_pet.id} со статусом {status.value}"):
        order = build_order(pet_id=created_pet.id, status=status, complete=status is OrderStatus.DELIVERED)
        cleanup.append(lambda: store_api.delete_order(order.id))

    response = store_api.place_order(order)

    assert_equal(response.status_code, 200, "Status code")
    body = assert_model(response, Order)
    assert_timezone_aware(body.ship_date, "shipDate")
    assert_equal(body, order)


@allure.story("Get order")
@allure.title("Получение заказа по id")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.regression
def test_get_order_by_id(store_api, created_order, wait):
    response = wait(lambda: store_api.get_order(created_order.id), 200)

    assert_equal(response.status_code, 200, "Status code")
    order = assert_model(response, Order)
    assert_equal(order.id, created_order.id, "Order id")
    assert_equal(order.pet_id, created_order.pet_id, "Order petId")
    assert_equal(order.quantity, created_order.quantity, "Order quantity")
    assert_equal(order.status, created_order.status, "Order status")


@allure.story("Delete order")
@allure.title("Удаление заказа")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.regression
def test_delete_order(store_api, created_order, wait):
    response = wait(lambda: store_api.delete_order(created_order.id), 200)

    assert_equal(response.status_code, 200, "Status code")
    assert_equal(assert_model(response, ApiResponse).message, str(created_order.id), "Message")

    with allure.step("Убедиться, что заказ больше не находится"):
        read_back = wait(lambda: store_api.get_order(created_order.id), 404)
    assert_equal(read_back.status_code, 404, "Status code")


@allure.story("Negative")
@allure.title("Запрос несуществующего заказа возвращает 404")
@allure.severity(allure.severity_level.MINOR)
@pytest.mark.negative
def test_get_nonexistent_order_returns_404(store_api):
    with allure.step("Взять id, которого нет на сервере"):
        order_id = unique_id()

    response = store_api.get_order(order_id)

    assert_equal(response.status_code, 404, "Status code")
    assert_equal(assert_model(response, ApiResponse).message, "Order not found", "Message")


@allure.story("Negative")
@allure.title("Удаление несуществующего заказа возвращает 404")
@allure.severity(allure.severity_level.MINOR)
@pytest.mark.negative
def test_delete_nonexistent_order_returns_404(store_api):
    with allure.step("Взять id, которого нет на сервере"):
        order_id = unique_id()

    response = store_api.delete_order(order_id)

    assert_equal(response.status_code, 404, "Status code")


@allure.story("Negative")
@allure.title("Нечисловой id заказа отклоняется")
@allure.severity(allure.severity_level.MINOR)
@pytest.mark.negative
def test_get_order_with_non_numeric_id_is_rejected(store_api):
    response = store_api.get_order("abc")

    assert_in(response.status_code, (400, 404), "Status code", reason="spec says 400, the demo server answers 404")
