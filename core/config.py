"""Test settings, read once from environment variables (and an optional .env file)."""
import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    base_url: str
    api_key: str
    request_timeout: float
    consistency_timeout: float
    log_level: str

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            base_url=os.getenv("BASE_URL", "https://petstore.swagger.io/v2").rstrip("/"),
            api_key=os.getenv("API_KEY", "special-key"),
            request_timeout=float(os.getenv("REQUEST_TIMEOUT", "15")),
            consistency_timeout=float(os.getenv("CONSISTENCY_TIMEOUT", "10")),
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        )


settings = Settings.from_env()
