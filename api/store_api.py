import requests

from core.http_client import HttpClient
from models import Order


class StoreApi:
    def __init__(self, http: HttpClient):
        self.http = http

    def inventory(self) -> requests.Response:
        return self.http.get("/store/inventory")

    def place_order(self, order: Order | dict) -> requests.Response:
        body = order.to_payload() if isinstance(order, Order) else order
        return self.http.post("/store/order", json=body)

    def get_order(self, order_id: int | str) -> requests.Response:
        return self.http.get(f"/store/order/{order_id}")

    def delete_order(self, order_id: int | str) -> requests.Response:
        return self.http.delete(f"/store/order/{order_id}")
