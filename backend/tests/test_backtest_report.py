"""결과 모으기와 판정 보고서 (#117). 가짜 거래 목록으로 판정·고르기·지표·보고서를 본다."""

from collections.abc import Callable
from datetime import date
from fractions import Fraction

import pytest

from krx_trade_scenario.backtest.replay import ReplaySettings, Trade
from krx_trade_scenario.backtest.report import (
    CANDIDATES,
    Periods,
    ResultSummary,
    Screening,
    Validation,
    adds_verdict,
    choose_setting,
    count_screening,
    merged,
    periods_of,
    rank_halves,
    readable_reason,
    render_report,
    summarize,
    validate,
    verdict,
)
from krx_trade_scenario.strategy.basis import BasisSettings
from krx_trade_scenario.strategy.eligibility import Criterion, CriterionOutcome, Eligibility

COMMITTED: int = 10_000_000
DAY: date = date(2023, 3, 2)


def trade(
    profit: int, started: date = DAY, rank: tuple[float, float, float] = (0, 2, 0.01)
) -> Trade:
    distance, reward_risk, planned_loss = rank
    return Trade(
        "068270",
        started,
        started,
        "sold_out",
        [],
        0,
        profit,
        COMMITTED,
        distance,
        reward_risk,
        planned_loss,
    )


def test_뒤_구간_거래가_300건_이상이고_평균이_0보다_크면_통과() -> None:
    assert verdict([trade(1)] * 300) == "합격"
    assert verdict([trade(1)] * 299) == "불합격"
    assert verdict([trade(1), trade(-1)] * 150) == "불합격"


def test_증액은_앞_구간에서_고른_설정이_증액을_켰을_때만_유지() -> None:
    assert adds_verdict(BasisSettings()) == "증액 유지"
    assert adds_verdict(BasisSettings(adds=False)) == "증액 빼기"


def test_앞_구간에서_거래_100건_이상인_설정_가운데_평균이_가장_큰_것을_고른다() -> None:
    front: dict[str, list[Trade]] = {
        "기본 안 2판": [trade(10)] * 100,
        "진입 폭 0.25": [trade(50)] * 99,
        "손절 거리 1.5": [trade(20)] * 120,
    }
    assert choose_setting(front) == "손절 거리 1.5"
    assert choose_setting({"기본 안 2판": [trade(10)] * 99}) is None


def test_기간은_앞_60퍼센트_뒤_40퍼센트로_자르고_3년보다_짧으면_멈춘다() -> None:
    periods: Periods | str = periods_of(date(2021, 12, 16), date(2026, 12, 16))
    assert periods == Periods(date(2021, 12, 16), date(2024, 12, 16), date(2026, 12, 16))
    assert isinstance(periods_of(date(2024, 1, 1), date(2026, 12, 1)), str)


def test_견줄_설정은_2판과_한_항목씩_바꾼_것이다() -> None:
    names: list[str] = [name for name, _ in CANDIDATES]
    assert names[0] == "기본 안 2판" and CANDIDATES[0][1] == BasisSettings()
    assert len(CANDIDATES) == 12
    assert "증액 없음" in names


PERIODS: Periods = Periods(date(2021, 12, 16), date(2024, 12, 16), date(2026, 12, 16))


def recording_run(
    runs: list[ReplaySettings], better: Callable[[BasisSettings], bool]
) -> Callable[[list[ReplaySettings]], list[list[Trade]]]:
    """설정마다 거래 150건. better 인 설정은 평균 30원, 나머지는 10원."""

    def run(batch: list[ReplaySettings]) -> list[list[Trade]]:
        runs.extend(batch)
        return [[trade(30 if better(s.basis) else 10)] * 150 for s in batch]

    return run


def test_고른_설정만_뒤_구간에서_한_번_돌고_증액_반대쪽을_견준다() -> None:
    """앞 구간에는 견줄 설정 12개, 뒤 구간에는 고른 설정과 그 증액 반대쪽 둘만 돈다."""
    runs: list[ReplaySettings] = []
    result: Validation = validate(recording_run(runs, lambda b: b.stop_distance != 1), PERIODS)
    front: list[ReplaySettings] = runs[:12]
    back: list[ReplaySettings] = runs[12:]
    assert result.chosen == "손절 거리 1.5" and result.settings_tried == 12
    assert all(s.first_day == PERIODS.first_day for s in front)
    assert all(s.last_start_day == PERIODS.split_day for s in front)
    assert [s.basis for s in back] == [
        BasisSettings(stop_distance=Fraction(3, 2)),
        BasisSettings(stop_distance=Fraction(3, 2), adds=False),
    ]
    assert all(s.first_day == PERIODS.split_day and s.last_start_day is None for s in back)


def test_증액_없음을_고르면_뒤_구간의_반대쪽은_증액_있음이다() -> None:
    runs: list[ReplaySettings] = []
    result: Validation = validate(recording_run(runs, lambda b: not b.adds), PERIODS)
    assert result.chosen == "증액 없음"
    assert [s.basis for s in runs[12:]] == [BasisSettings(adds=False), BasisSettings()]
    page: str = render_report(result, PERIODS, Screening())
    assert "증액 빼기 (앞 구간에서 정함)" in page and "증액 있음 (참고)" in page
    assert "<td>증액 없음 (고름)</td>" in page and "<th></th>" not in page


def test_고를_설정이_없으면_뒤_구간을_돌지_않고_불합격이다() -> None:
    runs: list[ReplaySettings] = []

    def few(batch: list[ReplaySettings]) -> list[list[Trade]]:
        runs.extend(batch)
        return [[trade(10)] * 99 for _ in batch]

    result: Validation = validate(few, PERIODS)
    assert result.chosen is None and len(runs) == 12
    assert '<span class="pill bad">불합격 (고를 설정 없음)</span>' in render_report(
        result, PERIODS, Screening()
    )


def test_요약_지표() -> None:
    trades: list[Trade] = [trade(100_000), trade(-400_000), trade(50_000), trade(-300_000)]
    summary: ResultSummary = summarize(trades)
    assert summary.count == 4 and summary.win_rate == 0.5
    assert summary.mean_profit == -137_500 and summary.median_profit == -125_000
    assert summary.median_ratio == pytest.approx(-125_000 / COMMITTED)
    assert [t.profit for t in summary.worst] == [-400_000, -300_000]
    assert summary.over_planned_loss == 0.25
    assert summary.by_year == {2023: (4, -550_000)}


def test_손실이_딱_3퍼센트면_넘긴_거래로_세지_않는다() -> None:
    assert summarize([trade(-300_000)]).over_planned_loss == 0.0
    assert summarize([trade(-300_001)]).over_planned_loss == 1.0


def test_추천_순위는_거리_손익비_계획_손실_차례로_줄_세운다() -> None:
    """거리는 소수 첫째 자리까지 같으면 같다고 보고 손익비가 큰 쪽이 먼저다."""
    near_good: Trade = trade(100, rank=(0.04, 3.0, 0.01))
    near_bad: Trade = trade(-100, rank=(0.01, 2.0, 0.01))
    far: Trade = trade(-300, rank=(1.0, 5.0, 0.01))
    top, bottom = rank_halves([far, near_bad, near_good, far])
    assert [t.profit for t in top] == [100, -100]
    assert [t.profit for t in bottom] == [-300, -300]


REPORT_WORDS: tuple[str, ...] = (
    "판정",
    "합격",
    "거래 수",
    "승률",
    "평균 손익",
    "중앙 손익",
    "가장 크게 잃은 거래",
    "계획 손실 3%",
    "증액 있음",
    "증액 없음",
    "해마다",
    "추천 순위",
    "시도한 설정 12개",
    "15:19",
    "상장폐지",
    "지수",
)


def test_보고서에_판정과_지표와_재지_못하는_것이_있다() -> None:
    result: Validation = validate(lambda batch: [[trade(10)] * 300 for _ in batch], PERIODS)
    page: str = render_report(result, PERIODS, Screening())
    assert '<span class="pill ok">합격</span>' in page
    assert [w for w in REPORT_WORDS if w not in page] == []


@pytest.mark.parametrize("profits", [[], [0]])
def test_거래가_없거나_하나여도_요약한다(profits: list[int]) -> None:
    assert summarize([trade(p) for p in profits]).count == len(profits)


def judged(cash: CriterionOutcome, reason: str | None = None) -> Eligibility:
    """이익의 현금 전환만 바꾼 하루의 판정. 나머지 넷은 통과."""
    names: list[str] = ["trend", "earnings", "foreign_selling", "new_shares"]
    criteria: list[Criterion] = [Criterion(n, "pass") for n in names]
    criteria.append(Criterion("cash_conversion", cash, reason))
    return Eligibility(criteria, cash == "pass")


def test_사도_되는_종목_판정을_기준마다_세고_가장_흔한_확인_못_한_이유를_싣는다() -> None:
    a: Screening = count_screening(
        [judged("pass"), judged("unknown", "financials.2023Q3.receivables:not_in_report")]
    )
    b: Screening = count_screening(
        [
            judged("unknown", "financials.2024Q1.receivables:not_in_report"),
            judged("unknown", "too_few_candles"),
        ]
    )
    total: Screening = merged(a, b)
    assert (total.days, total.eligible, total.outcomes[("cash_conversion", "unknown")]) == (4, 1, 3)
    page: str = render_report(validate(lambda batch: [[] for _ in batch], PERIODS), PERIODS, total)
    assert "판정 4건 가운데 다섯 기준을 모두 통과한 것 <b>1건 (25%)</b>" in page
    cash_row: str = (
        '<td>이익의 현금 전환</td><td class="num">1 (25%)</td><td class="num">0 (0%)</td>'
        '<td class="num">3 (75%)</td>'
    )
    assert cash_row in page
    assert "<td>재무 매출채권: 보고서에 없음 (2건)</td>" in page


def test_모든_설정이_0건이면_설정_표_대신_한_줄로_쓴다() -> None:
    page: str = render_report(
        validate(lambda batch: [[] for _ in batch], PERIODS), PERIODS, Screening()
    )
    assert "12개 설정 모두 거래 0건이다." in page and "<td>기본 안 2판</td>" not in page


def test_a_changed_receivables_account_is_said_in_words() -> None:
    said: str = "두 분기의 매출채권 항목이 달라 견줄 수 없음"
    assert readable_reason("receivables_account_changed") == said
