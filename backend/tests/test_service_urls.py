import pytest

from krx_trade_scenario.config import BASE_URL_FIELDS, REAL_SERVICE_URLS, Settings, get_settings


def read_settings(monkeypatch: pytest.MonkeyPatch, name: str, value: str) -> Settings:
    monkeypatch.setenv(name, value)
    return Settings()


@pytest.mark.parametrize("field", sorted(BASE_URL_FIELDS))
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


@pytest.mark.parametrize("field", list(REAL_SERVICE_URLS))
def test_tests_never_point_at_a_real_service(field: str) -> None:
    assert getattr(get_settings(), field).startswith("http://127.0.0.1:")


def test_every_service_url_setting_is_in_the_service_list() -> None:
    """서비스 주소 설정을 더하며 목록에 넣지 않으면, 테스트가 그 주소를 닫지 못한다."""
    url_fields: set[str] = {name for name in Settings.model_fields if name.endswith("_url")}
    assert url_fields - {"database_url"} == set(REAL_SERVICE_URLS)
    assert BASE_URL_FIELDS <= set(REAL_SERVICE_URLS)
