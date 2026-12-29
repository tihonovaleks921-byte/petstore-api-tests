from enum import Enum

from pydantic import Field

from models.common import ApiModel


class PetStatus(str, Enum):
    AVAILABLE = "available"
    PENDING = "pending"
    SOLD = "sold"


class Category(ApiModel):
    id: int
    name: str


class Tag(ApiModel):
    id: int
    name: str


class Pet(ApiModel):
    id: int
    name: str
    photo_urls: list[str] = Field(alias="photoUrls")
    category: Category | None = None
    tags: list[Tag] | None = None
    status: PetStatus | None = None
