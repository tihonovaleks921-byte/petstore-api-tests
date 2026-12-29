"""Test data factories. IDs are large and random so that parallel runs and other
people's traffic on the shared demo server do not collide with our data."""
import random
from datetime import datetime, timedelta, timezone

from faker import Faker

from models import Category, Order, OrderStatus, Pet, PetStatus, Tag, User

fake = Faker()

ID_MIN = 9_100_000_000
ID_MAX = 9_199_999_999


def unique_id() -> int:
    return random.randint(ID_MIN, ID_MAX)


def build_pet(**overrides) -> Pet:
    data = {
        "id": unique_id(),
        "name": f"qa-{fake.first_name().lower()}-{fake.pyint(1000, 9999)}",
        "photoUrls": [fake.image_url()],
        "category": Category(id=fake.pyint(1, 100), name=random.choice(["dogs", "cats", "birds"])),
        "tags": [Tag(id=fake.pyint(1, 100), name="autotest")],
        "status": PetStatus.AVAILABLE,
    }
    data.update(overrides)
    return Pet.model_validate(data)


def build_order(pet_id: int | None = None, **overrides) -> Order:
    ship_date = datetime.now(timezone.utc) + timedelta(days=fake.pyint(1, 10))
    data = {
        "id": unique_id(),
        "petId": pet_id if pet_id is not None else unique_id(),
        "quantity": fake.pyint(1, 5),
        "shipDate": ship_date.strftime("%Y-%m-%dT%H:%M:%S.000+0000"),
        "status": OrderStatus.PLACED,
        "complete": False,
    }
    data.update(overrides)
    return Order.model_validate(data)


def build_user(**overrides) -> User:
    data = {
        "id": unique_id(),
        "username": f"qa_{fake.user_name()}_{fake.pyint(10000, 99999)}",
        "firstName": fake.first_name(),
        "lastName": fake.last_name(),
        "email": fake.email(),
        "password": fake.password(length=12),
        "phone": fake.msisdn(),
        "userStatus": 1,
    }
    data.update(overrides)
    return User.model_validate(data)
