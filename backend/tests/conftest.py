from collections.abc import Iterator

import pytest

from krx_trade_scenario.config import Settings, get_settings


@pytest.fixture(autouse=True)
def ignore_local_env_file(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """테스트는 저장소 루트의 .env 를 읽지 않는다. 사용자의 설정에 따라 결과가 바뀌지 않게 한다."""
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
