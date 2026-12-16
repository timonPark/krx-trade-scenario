"""`krx-backtest collect`: 아이디·비밀번호로 토스 키를 풀어 모은다.

캐시와 출력, 로그에 키를 남기지 않는다.
"""

import logging
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from krx_trade_scenario.backtest import cli, store
from tests.conftest import TEST_PASSWORD, WRONG_PASSWORD, UseSettings
from tests.fake_dart import FAKE_DART_KEY, FakeDart
from tests.fake_toss import FAKE_ACCESS_TOKEN, FAKE_CLIENT_ID, FAKE_CLIENT_SECRET, FakeToss
from tests.test_backtest_collect import market  # noqa: F401  (fixture)

SECRETS: tuple[str, ...] = (FAKE_CLIENT_ID, FAKE_CLIENT_SECRET, FAKE_ACCESS_TOKEN, FAKE_DART_KEY)


def answer_prompts(monkeypatch: pytest.MonkeyPatch, login_id: str, password: str) -> None:
    monkeypatch.setattr("builtins.input", lambda prompt="": login_id)
    answers: Iterator[str] = iter([password])
    monkeypatch.setattr(cli.getpass, "getpass", lambda prompt="": next(answers))


@pytest.fixture
def no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    """테스트에서는 호출 간격을 두지 않는다 (간격은 test_backtest_collect 가 본다)."""
    monkeypatch.setattr("krx_trade_scenario.backtest.collect.pace_services", lambda gaps: None)


@pytest.mark.usefixtures("market", "no_waiting")
def test_collect_unlocks_the_key_and_leaves_no_secret_behind(
    toss_connected: Callable[..., TestClient],
    fake_dart: FakeDart,
    use_settings: UseSettings,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    toss_connected("jiho")
    use_settings(KRX_DART_KEY=FAKE_DART_KEY)
    answer_prompts(monkeypatch, "jiho", TEST_PASSWORD)

    cli.main(["collect", "--cache-dir", str(tmp_path)])

    assert store.has_data(tmp_path, "068270", "financials")
    texts: list[str] = [p.read_text(encoding="utf-8") for p in tmp_path.rglob("*.json")]
    printed: pytest.CaptureResult[str] = capsys.readouterr()
    texts += [printed.out, printed.err, caplog.text]
    for secret in SECRETS:
        assert all(secret not in text for text in texts)


def test_wrong_password_stops_before_collecting(
    toss_connected: Callable[..., TestClient],
    fake_toss: FakeToss,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    toss_connected("jiho")
    answer_prompts(monkeypatch, "jiho", WRONG_PASSWORD)

    with pytest.raises(SystemExit) as exit_info:
        cli.main(["collect", "--cache-dir", str(tmp_path)])

    assert exit_info.value.code == 1
    assert "맞지 않습니다" in capsys.readouterr().err
    assert list(tmp_path.iterdir()) == []


def test_an_account_without_a_toss_key_is_told_so(
    logged_in: Callable[..., TestClient],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    logged_in("jiho")
    answer_prompts(monkeypatch, "jiho", TEST_PASSWORD)

    with pytest.raises(SystemExit) as exit_info:
        cli.main(["collect", "--cache-dir", str(tmp_path)])

    assert exit_info.value.code == 1
    assert "토스 키가 없습니다" in capsys.readouterr().err
