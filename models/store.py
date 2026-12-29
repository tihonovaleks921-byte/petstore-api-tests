from datetime import datetime
from enum import Enum

from pydantic import Field, field_validator

from models.common import ApiModel


class OrderStatus(str, Enum):
    PLACED = "placed"
    APPROVED = "approved"
    DELIVERED = "delivered"


class Order(ApiModel):
    id: int
    pet_id: int = Field(alias="petId")
    quantity: int
    # Parsed into a timezone-aware datetime, so "Z", "+00:00" and other
    # equivalent spellings of the same moment compare equal.
    ship_date: datetime | None = Field(default=None, alias="shipDate")
    status: OrderStatus | None = None
    complete: bool = False

    @field_validator("quantity")
    @classmethod
    def quantity_not_negative(cls, value: int) -> int:
        if value < 0:
            raise ValueError("quantity must not be negative")
        return value
