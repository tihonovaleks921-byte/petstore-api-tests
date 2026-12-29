import allure
import pytest

from data.factories import build_order, unique_id
from models import Order, OrderStatus
from utils.assertions import (
    check_fields,
    check_json_object,
    check_mapping_types,
    check_message,
    check_model,
    check_models_equal,
    check_not_empty,
    check_status,
    check_status_in,
    check_timezone_aware,
)

pytestmark = [pytest.mark.store, allure.feature("Store")]


@allure.story("Inventory")
@allure.title("Инвентарь: словарь статус -> количество")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.smoke
def test_inventory_is_map_of_status_to_count(store_api):
    response = store_api.inventory()

    check_status(response, 200)
    inventory = check_json_object(response)
    check_not_empty(inventory, "inventory")
    check_mapping_types(inventory, str, int, "inventory", min_value=0)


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

    check_status(response, 200)
    body = check_model(response, Order)
    check_timezone_aware(body.ship_date, "shipDate")
    check_models_equal(body, order)


@allure.story("Get order")
@allure.title("Получение заказа по id")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.regression
def test_get_order_by_id(store_api, created_order, wait):
    response = wait(lambda: store_api.get_order(created_order.id), 200)

    check_status(response, 200)
    check_fields(
        check_model(response, Order),
        id=created_order.id,
        pet_id=created_order.pet_id,
        quantity=created_order.quantity,
        status=created_order.status,
    )


@allure.story("Delete order")
@allure.title("Удаление заказа")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.regression
def test_delete_order(store_api, created_order, wait):
    response = wait(lambda: store_api.delete_order(created_order.id), 200)

    check_status(response, 200)
    check_message(response, str(created_order.id))

    with allure.step("Убедиться, что заказ больше не находится"):
        read_back = wait(lambda: store_api.get_order(created_order.id), 404)
    check_status(read_back, 404)


@allure.story("Negative")
@allure.title("Запрос несуществующего заказа возвращает 404")
@allure.severity(allure.severity_level.MINOR)
@pytest.mark.negative
def test_get_nonexistent_order_returns_404(store_api):
    with allure.step("Взять id, которого нет на сервере"):
        order_id = unique_id()

    response = store_api.get_order(order_id)

    check_status(response, 404)
    check_message(response, "Order not found")


@allure.story("Negative")
@allure.title("Удаление несуществующего заказа возвращает 404")
@allure.severity(allure.severity_level.MINOR)
@pytest.mark.negative
def test_delete_nonexistent_order_returns_404(store_api):
    with allure.step("Взять id, которого нет на сервере"):
        order_id = unique_id()

    response = store_api.delete_order(order_id)

    check_status(response, 404)


@allure.story("Negative")
@allure.title("Нечисловой id заказа отклоняется")
@allure.severity(allure.severity_level.MINOR)
@pytest.mark.negative
def test_get_order_with_non_numeric_id_is_rejected(store_api):
    response = store_api.get_order("abc")

    check_status_in(response, (400, 404), reason="spec says 400, the demo server answers 404")
