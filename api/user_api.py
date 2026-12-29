import requests

from core.http_client import HttpClient
from models import User


class UserApi:
    def __init__(self, http: HttpClient):
        self.http = http

    def create(self, user: User | dict) -> requests.Response:
        return self.http.post("/user", json=_payload(user))

    def create_with_list(self, users: list[User]) -> requests.Response:
        return self.http.post("/user/createWithList", json=[_payload(u) for u in users])

    def create_with_array(self, users: list[User]) -> requests.Response:
        return self.http.post("/user/createWithArray", json=[_payload(u) for u in users])

    def get(self, username: str) -> requests.Response:
        return self.http.get(f"/user/{username}")

    def update(self, username: str, user: User | dict) -> requests.Response:
        return self.http.put(f"/user/{username}", json=_payload(user))

    def delete(self, username: str) -> requests.Response:
        return self.http.delete(f"/user/{username}")

    def login(self, username: str, password: str) -> requests.Response:
        return self.http.get("/user/login", params={"username": username, "password": password})

    def logout(self) -> requests.Response:
        return self.http.get("/user/logout")


def _payload(user: User | dict) -> dict:
    return user.to_payload() if isinstance(user, User) else user
