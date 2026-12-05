import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_production_rejects_default_or_short_secret() -> None:
    for weak in ("change-me-in-production", "curta"):
        with pytest.raises(ValidationError):
            Settings(_env_file=None, app_env="production", secret_key=weak)


def test_production_accepts_long_secret_and_development_keeps_default() -> None:
    assert Settings(_env_file=None, app_env="production", secret_key="x" * 32).app_env == "production"
    assert Settings(_env_file=None).secret_key == "change-me-in-production"
