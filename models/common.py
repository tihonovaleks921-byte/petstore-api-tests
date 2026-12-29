from pydantic import BaseModel, ConfigDict


class ApiModel(BaseModel):
    """Base model: unknown fields are ignored so that a new optional field on the
    server does not break every test, but missing or wrongly typed required
    fields fail validation."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    def to_payload(self) -> dict:
        return self.model_dump(by_alias=True, exclude_none=True, mode="json")


class ApiResponse(ApiModel):
    """Generic Petstore message: {"code": 200, "type": "unknown", "message": "..."}."""

    code: int
    type: str | None = None
    message: str | None = None
