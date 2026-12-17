"""`krx-backtest collect`: 아이디·비밀번호로 토스 키를 풀어 모은다.

캐시와 출력, 로그에 키를 남기지 않는다.
"""

import logging
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from krx_trade_scenario.backtest import cli, store
from krx_trade_scenario.backtest.replay import StockHistory
from krx_trade_scenario.backtest.store import StockEntry
from tests.conftest import TEST_PASSWORD, WRONG_PASSWORD, UseSettings
from tests.fake_dart import FAKE_DART_KEY, FakeDart
from tests.fake_toss import FAKE_ACCESS_TOKEN, FAKE_CLIENT_ID, FAKE_CLIENT_SECRET, FakeToss
from tests.test_backtest_collect import market  # noqa: F401  (fixture)
from tests.test_history_replay import rising_then_flat_history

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


def write_cache(root: Path) -> None:
    """150일 상승 + 22일 옆걸음 종목 하나와 판정 첫날."""
    history: StockHistory = rising_then_flat_history()
    store.write_stocks(root, [StockEntry(history.code, "셀트리온", 1_000_000_000)])
    store.write_data(root, history.code, "candles", history.candles)
    store.write_data(root, history.code, "flows", history.flows)
    store.write_financials(root, history.code, history.reports)
    store.write_json_atomically(root / "period.json", {"first_day": "2021-12-16"})


def test_report_writes_the_report_from_the_cache(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_cache(tmp_path)

    cli.main(["report", "--cache-dir", str(tmp_path)])

    page: str = (tmp_path / "report.html").read_text(encoding="utf-8")
    assert "과거 자료 검증" in page and "시도한 설정 12개" in page
    assert "판정: 불통과" in capsys.readouterr().out


def test_report_without_collected_data_says_so(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit):
        cli.main(["report", "--cache-dir", str(tmp_path)])
    assert "먼저 uv run krx-backtest collect" in capsys.readouterr().err
