import allure
import pytest

from data.factories import build_order, unique_id
from models import ApiResponse, Order, OrderStatus
from tests.markers import NEGATIVE, REGRESSION, SMOKE, STORE, module_marks
from utils.assertions import (
    assert_equal,
    assert_in,
    assert_json,
    assert_mapping_types,
    assert_model,
    assert_not_empty,
    assert_timezone_aware,
)

pytestmark = module_marks(STORE)


@allure.story("Inventory")
@allure.title("Инвентарь: словарь статус -> количество")
@SMOKE
def test_inventory_is_map_of_status_to_count(store_api):
    response = store_api.inventory()

    assert_equal(response.status_code, 200, message="Check status code")
    inventory = assert_json(response, dict, message="Check response is a JSON object")
    assert_not_empty(inventory, message="Check inventory is not empty")
    assert_mapping_types(inventory, str, int, message="Check inventory counts", min_value=0)


@allure.story("Place order")
@allure.title("Оформление заказа со статусом {param_id}")
@SMOKE
@pytest.mark.parametrize("status", list(OrderStatus), ids=lambda s: s.value)
def test_place_order(store_api, created_pet, cleanup, status):
    with allure.step(f"Подготовить заказ на питомца {created_pet.id} со статусом {status.value}"):
        order = build_order(pet_id=created_pet.id, status=status, complete=status is OrderStatus.DELIVERED)
        cleanup.append(lambda: store_api.delete_order(order.id))

    response = store_api.place_order(order)

    assert_equal(response.status_code, 200, message="Check status code")
    body = assert_model(response, Order, message="Check response matches Order schema")
    assert_timezone_aware(body.ship_date, message="Check shipDate has a time zone")
    assert_equal(body, order, message="Check order matches the request")


@allure.story("Get order")
@allure.title("Получение заказа по id")
@REGRESSION
def test_get_order_by_id(store_api, created_order, wait):
    response = wait(lambda: store_api.get_order(created_order.id), 200)

    assert_equal(response.status_code, 200, message="Check status code")
    order = assert_model(response, Order, message="Check response matches Order schema")
    assert_equal(order.id, created_order.id, message="Check order id")
    assert_equal(order.pet_id, created_order.pet_id, message="Check order petId")
    assert_equal(order.quantity, created_order.quantity, message="Check order quantity")
    assert_equal(order.status, created_order.status, message="Check order status")


@allure.story("Delete order")
@allure.title("Удаление заказа")
@REGRESSION
def test_delete_order(store_api, created_order, wait):
    response = wait(lambda: store_api.delete_order(created_order.id), 200)

    assert_equal(response.status_code, 200, message="Check status code")
    api_response = assert_model(response, ApiResponse, message="Check response matches ApiResponse schema")
    assert_equal(api_response.message, str(created_order.id), message="Check response message")

    with allure.step("Убедиться, что заказ больше не находится"):
        read_back = wait(lambda: store_api.get_order(created_order.id), 404)
    assert_equal(read_back.status_code, 404, message="Check status code")


@allure.story("Negative")
@allure.title("Запрос несуществующего заказа возвращает 404")
@NEGATIVE
def test_get_nonexistent_order_returns_404(store_api):
    with allure.step("Взять id, которого нет на сервере"):
        order_id = unique_id()

    response = store_api.get_order(order_id)

    assert_equal(response.status_code, 404, message="Check status code")
    api_response = assert_model(response, ApiResponse, message="Check response matches ApiResponse schema")
    assert_equal(api_response.message, "Order not found", message="Check response message")


@allure.story("Negative")
@allure.title("Удаление несуществующего заказа возвращает 404")
@NEGATIVE
def test_delete_nonexistent_order_returns_404(store_api):
    with allure.step("Взять id, которого нет на сервере"):
        order_id = unique_id()

    response = store_api.delete_order(order_id)

    assert_equal(response.status_code, 404, message="Check status code")


@allure.story("Negative")
@allure.title("Нечисловой id заказа отклоняется")
@NEGATIVE
def test_get_order_with_non_numeric_id_is_rejected(store_api):
    response = store_api.get_order("abc")

    assert_in(
        response.status_code, (400, 404),
        message="Check status code for invalid order id",
        reason="spec says 400, the demo server answers 404",
    )
