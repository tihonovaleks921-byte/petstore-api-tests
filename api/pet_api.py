import requests

from core.http_client import HttpClient
from models import Pet, PetStatus


class PetApi:
    """/pet endpoints. Methods return the raw Response: tests decide what to assert."""

    def __init__(self, http: HttpClient):
        self.http = http

    def create(self, pet: Pet | dict) -> requests.Response:
        return self.http.post("/pet", json=_payload(pet))

    def update(self, pet: Pet | dict) -> requests.Response:
        return self.http.put("/pet", json=_payload(pet))

    def get(self, pet_id: int | str) -> requests.Response:
        return self.http.get(f"/pet/{pet_id}")

    def delete(self, pet_id: int | str) -> requests.Response:
        return self.http.delete(f"/pet/{pet_id}")

    def find_by_status(self, *statuses: PetStatus | str) -> requests.Response:
        values = [s.value if isinstance(s, PetStatus) else s for s in statuses]
        return self.http.get("/pet/findByStatus", params={"status": values})

    def update_with_form(self, pet_id: int, name: str | None = None,
                         status: PetStatus | str | None = None) -> requests.Response:
        form = {}
        if name is not None:
            form["name"] = name
        if status is not None:
            form["status"] = status.value if isinstance(status, PetStatus) else status
        return self.http.post(f"/pet/{pet_id}", data=form)

    def create_raw(self, body: str) -> requests.Response:
        """Send an arbitrary (possibly broken) body, for negative tests."""
        return self.http.post("/pet", data=body, headers={"Content-Type": "application/json"})


def _payload(pet: Pet | dict) -> dict:
    return pet.to_payload() if isinstance(pet, Pet) else pet
