"""Environment configuration tests."""

from chamberloop.config import Settings


def test_default_settings(monkeypatch) -> None:
    monkeypatch.delenv("CHAMBERLOOP_TEMPORAL_ADDRESS", raising=False)
    monkeypatch.delenv("CHAMBERLOOP_LOG_LEVEL", raising=False)
    settings = Settings.from_env()
    assert settings.temporal_address == "localhost:7233"
    assert settings.log_level == "INFO"


def test_environment_overrides(monkeypatch) -> None:
    monkeypatch.setenv("CHAMBERLOOP_TEMPORAL_ADDRESS", "temporal:7233")
    monkeypatch.setenv("CHAMBERLOOP_LOG_LEVEL", "debug")
    settings = Settings.from_env()
    assert settings.temporal_address == "temporal:7233"
    assert settings.log_level == "DEBUG"
