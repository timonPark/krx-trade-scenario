"""종목의 테마: 네이버 증권의 테마를 하루 한 번 모두 받아 종목마다 찾는다 (가짜 네이버 서버)."""

from datetime import date

import pytest

from krx_trade_scenario.collect.themes import themes_of
from krx_trade_scenario.outbound import ServiceRefused
from tests.fake_naver import FakeNaver

TODAY: date = date(2026, 12, 11)
CELLTRION: str = "068270"


def test_themes_with_fewer_stocks_come_first(fake_naver: FakeNaver) -> None:
    fake_naver.themes = {
        "밸류업": [CELLTRION, "005930", "000660"],
        "반도체": ["005930", "000660"],
        "바이오시밀러": [CELLTRION, "207940"],
    }

    assert themes_of(CELLTRION, TODAY) == ["바이오시밀러", "밸류업"]
    assert themes_of("00680K", TODAY) == []


def test_every_page_of_themes_and_stocks_is_read(fake_naver: FakeNaver) -> None:
    fake_naver.list_page_size = 2
    fake_naver.themes = {f"테마{i}": ["000001", "000002", CELLTRION] for i in range(5)}

    assert len(themes_of(CELLTRION, TODAY)) == 5


def test_themes_are_received_once_a_day(fake_naver: FakeNaver) -> None:
    fake_naver.themes = {"바이오시밀러": [CELLTRION]}
    themes_of(CELLTRION, TODAY)
    asked: int = len(fake_naver.requests)

    themes_of("005930", TODAY)
    assert len(fake_naver.requests) == asked

    themes_of(CELLTRION, date(2026, 12, 14))
    assert len(fake_naver.requests) == asked * 2


def test_one_failed_theme_is_not_shown_as_a_full_answer(fake_naver: FakeNaver) -> None:
    fake_naver.themes = {"바이오시밀러": [CELLTRION], "밸류업": [CELLTRION]}
    fake_naver.broken_theme = 2
    with pytest.raises(ServiceRefused):
        themes_of(CELLTRION, TODAY)

    fake_naver.broken_theme = None
    assert len(themes_of(CELLTRION, TODAY)) == 2


def test_no_theme_at_all_means_the_shape_changed(fake_naver: FakeNaver) -> None:
    with pytest.raises(ServiceRefused) as refused:
        themes_of(CELLTRION, TODAY)

    assert refused.value.reason == "naver_changed"


def test_theme_lost_between_pages_is_asked_again(fake_naver: FakeNaver) -> None:
    fake_naver.list_page_size = 2
    fake_naver.themes = {name: [CELLTRION] for name in ("가", "나", "다", "라")}
    fake_naver.shifted_theme_lists = 1

    assert themes_of(CELLTRION, TODAY) == ["가", "나", "다", "라"]


def test_theme_lost_every_time_is_not_shown_as_a_full_answer(fake_naver: FakeNaver) -> None:
    fake_naver.list_page_size = 2
    fake_naver.themes = {name: [CELLTRION] for name in ("가", "나", "다", "라")}
    fake_naver.shifted_theme_lists = 100

    with pytest.raises(ServiceRefused):
        themes_of(CELLTRION, TODAY)
