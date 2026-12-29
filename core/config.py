"""Environment-aware settings.

Pure functions only: nothing is loaded at import time. pytest fixtures in
tests/conftest.py call them (see `env_name` and `settings`).

The environment is chosen by `pytest --env <name>`, else by the ENV variable,
else it is `demo`. Values are taken, highest priority first, from:
  1. process environment variables (CI secrets, one-off overrides);
  2. a local `.env` file in the project root (personal settings, not committed);
  3. `config/envs/<name>.env`;
  4. defaults below.
"""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent.parent
ENVS_DIR = ROOT / "config" / "envs"
DEFAULT_ENV = "demo"

DEFAULTS = {
    "API_KEY": "special-key",
    "REQUEST_TIMEOUT": "15",
    "CONSISTENCY_TIMEOUT": "10",
    "LOG_LEVEL": "INFO",
}


@dataclass(frozen=True)
class Settings:
    env: str
    base_url: str
    api_key: str
    request_timeout: float
    consistency_timeout: float
    log_level: str


def available_envs() -> list[str]:
    return sorted(p.stem for p in ENVS_DIR.glob("*.env") if not p.stem.startswith("_"))


def resolve_env_name(cli_value: str | None = None) -> str:
    """--env option first, then the ENV variable, then the default."""
    return cli_value or os.getenv("ENV") or DEFAULT_ENV


def load_settings(name: str) -> Settings:
    env_file = ENVS_DIR / f"{name}.env"
    if not env_file.is_file():
        raise ValueError(
            f"Unknown environment {name!r}. Available: {', '.join(available_envs())}. "
            f"Add {env_file.relative_to(ROOT)} to create it."
        )

    file_values = dotenv_values(env_file)
    local_values = dotenv_values(ROOT / ".env") if (ROOT / ".env").is_file() else {}

    def get(key: str) -> str:
        for source in (os.environ, local_values, file_values, DEFAULTS):
            value = source.get(key)
            if value:
                return value
        raise ValueError(f"{key} is not set for environment {name!r} ({env_file.name})")

    return Settings(
        env=name,
        base_url=get("BASE_URL").rstrip("/"),
        api_key=get("API_KEY"),
        request_timeout=float(get("REQUEST_TIMEOUT")),
        consistency_timeout=float(get("CONSISTENCY_TIMEOUT")),
        log_level=get("LOG_LEVEL").upper(),
    )
