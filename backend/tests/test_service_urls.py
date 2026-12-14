import pytest

from krx_trade_scenario.config import REAL_SERVICE_URLS, Settings


def read_settings(monkeypatch: pytest.MonkeyPatch, name: str, value: str) -> Settings:
    monkeypatch.setenv(name, value)
    return Settings()


@pytest.mark.parametrize(
    "field", ["toss_base_url", "telegram_base_url", "dart_base_url", "naver_base_url"]
)
def test_base_urls_lose_spaces_and_the_trailing_slash(
    monkeypatch: pytest.MonkeyPatch, field: str
) -> None:
    settings: Settings = read_settings(
        monkeypatch, f"KRX_{field.upper()}", " https://example.test/ "
    )

    assert getattr(settings, field) == "https://example.test"


def test_public_ip_url_keeps_its_trailing_slash(monkeypatch: pytest.MonkeyPatch) -> None:
    settings: Settings = read_settings(
        monkeypatch, "KRX_PUBLIC_IP_URL", " https://example.test/ip/ "
    )

    assert settings.public_ip_url == "https://example.test/ip/"


@pytest.mark.parametrize("blank", ["", "  "])
@pytest.mark.parametrize("field", list(REAL_SERVICE_URLS))
def test_blank_service_url_means_the_real_service(
    monkeypatch: pytest.MonkeyPatch, field: str, blank: str
) -> None:
    settings: Settings = read_settings(monkeypatch, f"KRX_{field.upper()}", blank)

    assert getattr(settings, field) == REAL_SERVICE_URLS[field]
