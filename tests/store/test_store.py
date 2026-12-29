import re

import allure
import pytest

from data.factories import build_order, unique_id
from models import ApiResponse, Order, OrderStatus
from utils.assertions import assert_status, parse_as

pytestmark = [pytest.mark.store, allure.feature("Store")]

SHIP_DATE_FORMAT = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}[+-]\d{4}$")


@allure.story("Inventory")
@pytest.mark.smoke
def test_inventory_is_map_of_status_to_count(store_api):
    response = store_api.inventory()

    assert_status(response, 200)
    inventory = response.json()
    assert isinstance(inventory, dict) and inventory, "Inventory must be a non-empty object"
    assert all(isinstance(k, str) and isinstance(v, int) and v >= 0 for k, v in inventory.items())


@allure.story("Place order")
@pytest.mark.smoke
@pytest.mark.parametrize("status", list(OrderStatus), ids=lambda s: s.value)
def test_place_order(store_api, created_pet, cleanup, status):
    order = build_order(pet_id=created_pet.id, status=status, complete=status is OrderStatus.DELIVERED)
    cleanup.append(lambda: store_api.delete_order(order.id))

    response = store_api.place_order(order)

    assert_status(response, 200)
    body = parse_as(response, Order)
    assert body.model_dump(exclude={"ship_date"}) == order.model_dump(exclude={"ship_date"})
    assert SHIP_DATE_FORMAT.match(body.ship_date or ""), f"Unexpected shipDate: {body.ship_date}"


@allure.story("Get order")
@pytest.mark.regression
def test_get_order_by_id(store_api, created_order, wait):
    response = wait(lambda: store_api.get_order(created_order.id), 200)

    assert_status(response, 200)
    body = parse_as(response, Order)
    assert (body.id, body.pet_id, body.quantity, body.status) == (
        created_order.id, created_order.pet_id, created_order.quantity, created_order.status,
    )


@allure.story("Delete order")
@pytest.mark.regression
def test_delete_order(store_api, created_order, wait):
    response = wait(lambda: store_api.delete_order(created_order.id), 200)

    assert_status(response, 200)
    assert parse_as(response, ApiResponse).message == str(created_order.id)
    assert_status(wait(lambda: store_api.get_order(created_order.id), 404), 404)


@allure.story("Negative")
@pytest.mark.negative
def test_get_nonexistent_order_returns_404(store_api):
    response = store_api.get_order(unique_id())

    assert_status(response, 404)
    assert parse_as(response, ApiResponse).message == "Order not found"


@allure.story("Negative")
@pytest.mark.negative
def test_delete_nonexistent_order_returns_404(store_api):
    assert_status(store_api.delete_order(unique_id()), 404)


@allure.story("Negative")
@pytest.mark.negative
def test_get_order_with_non_numeric_id_is_rejected(store_api):
    response = store_api.get_order("abc")

    # The spec documents 400 for an invalid ID; the demo server answers 404.
    assert response.status_code in (400, 404), response.text
