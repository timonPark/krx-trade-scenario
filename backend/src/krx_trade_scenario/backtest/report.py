"""과거 자료 검증의 판정과 보고서 (에픽 #113, #117, 기본 안 4장).

기간을 앞 60%(숫자 고르기)와 뒤 40%(검증)로 자른다. 앞 구간에서 견줄 설정을 모두 돌려 비용을 뺀
평균 손익이 가장 큰 설정을 고르고, 뒤 구간에는 고른 설정과 그 증액 반대쪽만 한 번씩 돌린다.
뒤 구간 결과를 보고 설정을 다시 고르지 않는다.
"""

import html
import re
import statistics
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from fractions import Fraction

from krx_trade_scenario.backtest.replay import ReplaySettings, Trade, amount_of
from krx_trade_scenario.strategy.basis import BasisSettings
from krx_trade_scenario.strategy.eligibility import Eligibility

FRONT_SHARE: Fraction = Fraction(3, 5)
MIN_DAYS: int = 3 * 365
MIN_FRONT_TRADES: int = 100
PASS_MIN_TRADES: int = 300
PLANNED_LOSS_LIMIT: float = 0.03
WORST_COUNT: int = 5
COMMITTED_AMOUNT: int = ReplaySettings().committed_amount
# 기본 안 2판과, 4장 "과거 자료로 가릴 것" 표에서 한 항목씩 바꾼 설정.
CANDIDATES: list[tuple[str, BasisSettings]] = [
    ("기본 안 2판", BasisSettings()),
    ("진입 폭 0.25", BasisSettings(entry_width=Fraction(1, 4))),
    ("진입 폭 0.75", BasisSettings(entry_width=Fraction(3, 4))),
    ("손절 거리 1.5", BasisSettings(stop_distance=Fraction(3, 2))),
    ("장중 손절 0.5", BasisSettings(emergency_distance=Fraction(1, 2))),
    ("장중 손절 없음", BasisSettings(emergency_distance=None)),
    ("돌파 거래량 1.25", BasisSettings(add_volume_times=Fraction(5, 4))),
    ("돌파 거래량 1.75", BasisSettings(add_volume_times=Fraction(7, 4))),
    ("고점 60일", BasisSettings(high_days=60)),
    ("목표 두 단계 0.5·1.0", BasisSettings(target_multiples=(Fraction(1, 2), Fraction(1)))),
    ("손익비 하한 1.5", BasisSettings(min_reward_risk=Fraction(3, 2))),
    ("증액 없음", BasisSettings(adds=False)),
]
UNMEASURED: tuple[str, ...] = (
    "15:19 의 과거 가격이 없어 장 마감 판정에 일봉 종가를 썼다.",
    "상장폐지된 종목이 빠져 결과가 실제보다 좋게 나온다 (토스가 그 종목의 일봉을 주지 않는다).",
    "지수 자료가 없어 시장 전체가 내릴 때를 따로 보지 않았다.",
    "장중 가격의 차례를 일봉으로 짐작했다 (시가 → 저가 → 고가, 산 날은 보수적으로).",
    "앞 구간에서 산 거래는 뒤 구간에 끝나도 앞 구간 성과로 세어 설정 고르기에 들어간다 "
    "(나누는 날 뒤 최대 20거래일).",
    "앞·뒤 구간을 따로 돌려, 나누는 날 보유가 남은 종목에도 뒤 구간이 새 전략을 쓸 수 있다.",
)

# 사도 되는 종목의 다섯 기준 (GLOSSARY "사도 되는 종목").
CRITERIA: dict[str, str] = {
    "trend": "추세",
    "earnings": "실적",
    "cash_conversion": "이익의 현금 전환",
    "foreign_selling": "외국인 3거래일 연속 순매도 아님",
    "new_shares": "최근 20거래일 신주 공시 없음",
}
# 확인 못 한 이유 "<항목>:<이유>" 를 읽는 말로 (화면의 frontend/src/stock.ts 와 같은 말).
ITEM_NAMES: dict[str, str] = {
    "financials": "재무",
    "revenue": "매출액",
    "operating_income": "영업이익",
    "net_income": "당기순이익",
    "receivables": "매출채권",
    "operating_cash_flow": "영업활동 현금흐름",
    "disclosures": "공시",
    "flows": "수급",
    "daily": "일봉",
}
REASON_NAMES: dict[str, str] = {
    "no_report": "보고서가 아직 없음",
    "not_in_report": "보고서에 없음",
    "no_previous_report": "앞 분기 보고서가 없어 분기 단독값을 구할 수 없음",
    "not_collected": "모으지 못함",
    "too_few_candles": "일봉이 모자람",
}
QUARTER: re.Pattern[str] = re.compile(r"\d{4}Q\d")

Runner = Callable[[list[ReplaySettings]], list[list[Trade]]]


@dataclass(frozen=True)
class Periods:
    first_day: date
    split_day: date
    last_day: date


@dataclass(frozen=True)
class ResultSummary:
    """거래 목록의 지표. 비율은 투입 금액에 대한 손익이고,
    mean_bought_ratio 는 실제로 산 금액에 대한 손익이다."""

    count: int
    win_rate: float
    mean_profit: float
    median_profit: float
    mean_ratio: float
    median_ratio: float
    mean_bought_ratio: float
    worst: list[Trade]
    over_planned_loss: float
    by_year: dict[int, tuple[int, int]]


@dataclass(frozen=True)
class Screening:
    """앞 구간에서 종목마다 날마다 한 사도 되는 종목 판정을 센 것. 거래가 왜 적은지 보인다."""

    days: int = 0
    eligible: int = 0
    outcomes: Counter[tuple[str, str]] = field(default_factory=Counter)
    reasons: Counter[tuple[str, str]] = field(default_factory=Counter)


def readable_reason(raw: str) -> str:
    """확인 못 한 이유를 읽는 말로. 분기는 빼서 분기가 달라도 같은 이유로 센다.

    예: financials.2023Q3.receivables:not_in_report → 재무 매출채권: 보고서에 없음
    """
    item, _, reason = raw.rpartition(":")
    words: list[str] = [
        ITEM_NAMES.get(w, w) for w in item.split(".") if w and not QUARTER.fullmatch(w)
    ]
    said: str = REASON_NAMES.get(reason, reason)
    return f"{' '.join(words)}: {said}" if words else said


def count_screening(judged: list[Eligibility]) -> Screening:
    outcomes: Counter[tuple[str, str]] = Counter(
        (c.name, c.outcome) for j in judged for c in j.criteria
    )
    reasons: Counter[tuple[str, str]] = Counter(
        (c.name, readable_reason(c.reason or ""))
        for j in judged
        for c in j.criteria
        if c.outcome == "unknown"
    )
    return Screening(len(judged), sum(j.eligible for j in judged), outcomes, reasons)


def merged(a: Screening, b: Screening) -> Screening:
    return Screening(
        a.days + b.days, a.eligible + b.eligible, a.outcomes + b.outcomes, a.reasons + b.reasons
    )


@dataclass(frozen=True)
class Validation:
    """앞 구간 설정마다의 거래, 고른 설정, 뒤 구간의 고른 설정·증액 반대쪽 거래, 돌린 설정 수."""

    front: dict[str, list[Trade]]
    chosen: str | None
    back: list[Trade]
    back_flipped: list[Trade]
    settings_tried: int


def periods_of(first_day: date, last_day: date) -> Periods | str:
    """앞 60%·뒤 40% 로 날짜를 자른다. 3년보다 짧으면 멈추는 이유를 돌려준다."""
    days: int = (last_day - first_day).days
    if days < MIN_DAYS:
        return f"자료가 {days}일뿐이라 3년보다 짧다. 검증을 멈춘다."
    split: date = first_day + timedelta(days=round(days * FRONT_SHARE))
    return Periods(first_day, split, last_day)


def mean_profit(trades: list[Trade]) -> float:
    return statistics.fmean(t.profit for t in trades) if trades else 0.0


def verdict(back: list[Trade]) -> str:
    """기본 안 4장: 뒤 구간 거래 300건 이상, 비용을 뺀 평균 손익 > 0."""
    return "통과" if len(back) >= PASS_MIN_TRADES and mean_profit(back) > 0 else "불통과"


def adds_verdict(chosen: BasisSettings) -> str:
    """증액은 앞 구간 고르기에서 정한다 (에픽 #113): 고른 설정이 증액을 켰으면 유지."""
    return "증액 유지" if chosen.adds else "증액 빼기"


def verdict_text(result: Validation) -> str:
    return verdict(result.back) if result.chosen else "불통과 (고를 설정 없음)"


def choose_setting(front: dict[str, list[Trade]]) -> str | None:
    """앞 구간 거래 100건 이상인 설정 가운데 평균 손익이 가장 큰 것. 없으면 None."""
    enough: dict[str, list[Trade]] = {
        name: trades for name, trades in front.items() if len(trades) >= MIN_FRONT_TRADES
    }
    return max(enough, key=lambda name: mean_profit(enough[name])) if enough else None


def validate(run: Runner, periods: Periods) -> Validation:
    """앞 구간에서 설정을 고르고, 뒤 구간에는 고른 설정과 그 증액 반대쪽만 돌린다."""
    front_settings: list[ReplaySettings] = [
        ReplaySettings(basis=basis, first_day=periods.first_day, last_start_day=periods.split_day)
        for _, basis in CANDIDATES
    ]
    names: list[str] = [name for name, _ in CANDIDATES]
    front: dict[str, list[Trade]] = dict(zip(names, run(front_settings), strict=True))
    chosen: str | None = choose_setting(front)
    if chosen is None:
        return Validation(front, None, [], [], len(CANDIDATES))
    basis: BasisSettings = dict(CANDIDATES)[chosen]
    flipped: BasisSettings = replace(basis, adds=not basis.adds)
    back_settings: list[ReplaySettings] = [
        ReplaySettings(basis=b, first_day=periods.split_day) for b in (basis, flipped)
    ]
    back, back_flipped = run(back_settings)
    return Validation(front, chosen, back, back_flipped, len(CANDIDATES))


def average(values: list[float]) -> float:
    return statistics.fmean(values) if values else 0.0


def middle_of(values: list[float]) -> float:
    return statistics.median(values) if values else 0.0


def share(part: list[float], count: int) -> float:
    return len(part) / count if count else 0.0


def summarize(trades: list[Trade]) -> ResultSummary:
    """손실이 투입 금액의 3% 를 넘은 거래를 센다 (딱 3% 는 세지 않는다)."""
    ratios: list[float] = [t.profit_ratio for t in trades]
    bought: list[float] = [t.profit / b for t in trades if (b := amount_of(t.fills, "buy"))]
    losing: list[Trade] = sorted([t for t in trades if t.profit < 0], key=lambda t: t.profit)
    count: int = len(trades)
    return ResultSummary(
        count=count,
        win_rate=len([t for t in trades if t.profit > 0]) / count if count else 0.0,
        mean_profit=mean_profit(trades),
        median_profit=middle_of([float(t.profit) for t in trades]),
        mean_ratio=average(ratios),
        median_ratio=middle_of(ratios),
        mean_bought_ratio=average(bought),
        worst=losing[:WORST_COUNT],
        over_planned_loss=share([r for r in ratios if -r > PLANNED_LOSS_LIMIT], count),
        by_year=profit_by_start_year(trades),
    )


def profit_by_start_year(trades: list[Trade]) -> dict[int, tuple[int, int]]:
    """시작한 해마다 (거래 수, 손익 합)."""
    found: dict[int, tuple[int, int]] = {}
    for each in trades:
        count, total = found.get(each.started.year, (0, 0))
        found[each.started.year] = (count + 1, total + each.profit)
    return dict(sorted(found.items()))


def rank_key(each: Trade) -> tuple[float, float, float]:
    """기본 안 5.1: 거리(소수 첫째 자리)가 가까울수록, 손익비가 클수록,
    계획 손실이 작을수록 먼저."""
    return (round(each.entry_distance, 1), -each.reward_risk, each.planned_loss)


def rank_halves(trades: list[Trade]) -> tuple[list[Trade], list[Trade]]:
    """추천 순위로 줄 세운 위 절반과 아래 절반."""
    ordered: list[Trade] = sorted(trades, key=rank_key)
    middle: int = len(ordered) // 2
    return ordered[:middle], ordered[middle:]


def format_won(value: float) -> str:
    return f"{round(value):,}원"


def format_percent(value: float) -> str:
    return f"{value * 100:.2f}%"


def summary_rows(summary: ResultSummary) -> list[tuple[str, str]]:
    """비율(%)은 투입 금액에 대한 손익이다."""
    mean: str = f"{format_won(summary.mean_profit)} ({format_percent(summary.mean_ratio)})"
    median: str = f"{format_won(summary.median_profit)} ({format_percent(summary.median_ratio)})"
    return [
        ("거래 수", f"{summary.count:,}건"),
        ("승률", format_percent(summary.win_rate)),
        ("평균 손익 (비용 뺌, 투입 금액 대비)", mean),
        ("중앙 손익 (투입 금액 대비)", median),
        ("평균 손익 (실제로 산 금액 대비)", format_percent(summary.mean_bought_ratio)),
        ("계획 손실 3% 를 넘긴 거래", format_percent(summary.over_planned_loss)),
    ]


def render_table(rows: list[tuple[str, ...]], head: tuple[str, ...]) -> str:
    cells: str = "".join(f"<th>{html.escape(h)}</th>" for h in head)
    body: str = "".join(
        "<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in row) + "</tr>" for row in rows
    )
    return f"<table><tr>{cells}</tr>{body}</table>"


def summary_section(title: str, trades: list[Trade]) -> str:
    summary: ResultSummary = summarize(trades)
    worst: list[tuple[str, ...]] = [
        (t.code, t.started.isoformat(), t.ended.isoformat(), format_won(t.profit), t.end_reason)
        for t in summary.worst
    ]
    years: list[tuple[str, ...]] = [
        (str(y), f"{n:,}건", format_won(total)) for y, (n, total) in summary.by_year.items()
    ]
    return (
        f"<h2>{html.escape(title)}</h2>"
        + render_table(summary_rows(summary), ("항목", "값"))
        + "<h3>가장 크게 잃은 거래</h3>"
        + render_table(worst, ("종목", "시작", "끝", "손익", "끝난 이유"))
        + "<h3>해마다의 손익 (시작한 해)</h3>"
        + render_table(years, ("해", "거래", "손익 합"))
    )


def ranking_section(trades: list[Trade]) -> str:
    top, bottom = rank_halves(trades)
    rows: list[tuple[str, ...]] = [
        ("위 절반", f"{len(top):,}건", format_won(mean_profit(top))),
        ("아래 절반", f"{len(bottom):,}건", format_won(mean_profit(bottom))),
    ]
    return "<h2>추천 순위 (기본 안 5.1)</h2>" + render_table(rows, ("순위", "거래", "평균 손익"))


def percent(count: int, total: int) -> str:
    return f"{count / total:.0%}" if total else "-"


def top_reason(screening: Screening, name: str) -> str:
    found: list[tuple[str, int]] = [
        (reason, n) for (c, reason), n in screening.reasons.most_common() if c == name
    ]
    return f"{found[0][0]} ({found[0][1]:,}건)" if found else "-"


def screening_row(screening: Screening, name: str, label: str) -> tuple[str, ...]:
    counts: list[int] = [screening.outcomes[(name, o)] for o in ("pass", "fail", "unknown")]
    cells: list[str] = [f"{n:,} ({percent(n, screening.days)})" for n in counts]
    return (label, *cells, top_reason(screening, name))


def screening_section(screening: Screening) -> str:
    """기준마다 통과·불통과·확인 못 함. 하나라도 통과가 아니면 그날 전략을 쓰지 않는다."""
    rows: list[tuple[str, ...]] = [
        screening_row(screening, n, label) for n, label in CRITERIA.items()
    ]
    share: str = percent(screening.eligible, screening.days)
    head: str = (
        "<h2>사도 되는 종목 판정 (앞 구간)</h2>"
        f"<p>종목마다 날마다 한 판정 {screening.days:,}건 가운데 다섯 기준을 모두 통과한 것 "
        f"{screening.eligible:,}건 ({share}). 하나라도 통과가 아니면 그날은 전략을 쓰지 않는다.</p>"
    )
    head_row: tuple[str, ...] = (
        "기준",
        "통과",
        "불통과",
        "확인 못 함",
        "확인 못 한 가장 흔한 이유",
    )
    return head + render_table(rows, head_row)


def front_section(result: Validation) -> str:
    head: str = f"<h2>앞 구간: 시도한 설정 {result.settings_tried}개</h2>"
    if not any(result.front.values()):
        return head + f"<p>{result.settings_tried}개 설정 모두 거래 0건이다.</p>"
    rows: list[tuple[str, ...]] = [
        (
            f"{name} (고름)" if name == result.chosen else name,
            f"{len(trades):,}건",
            format_won(mean_profit(trades)),
        )
        for name, trades in result.front.items()
    ]
    return head + render_table(rows, ("설정", "거래", "평균 손익"))


def trade_row(label: str, trades: list[Trade]) -> tuple[str, ...]:
    return (label, f"{len(trades):,}건", format_won(mean_profit(trades)))


def adds_section(result: Validation, chosen: BasisSettings) -> str:
    """증액 판정은 앞 구간 고르기의 결과다. 뒤 구간의 반대쪽은 참고로만 싣는다."""
    front_rows: list[tuple[str, ...]] = [
        trade_row(name, result.front[name]) for name in ("기본 안 2판", "증액 없음")
    ]
    side: str = "증액 없음" if chosen.adds else "증액 있음"
    back_rows: list[tuple[str, ...]] = [
        trade_row("고른 설정 (판정)", result.back),
        trade_row(f"{side} (참고)", result.back_flipped),
    ]
    head: tuple[str, ...] = ("설정", "거래", "평균 손익")
    return (
        f"<h2>증액 있음·없음: {adds_verdict(chosen)} (앞 구간에서 정함)</h2>"
        + render_table(front_rows, head)
        + "<h3>뒤 구간 (참고, 판정에 쓰지 않음)</h3>"
        + render_table(back_rows, head)
    )


def criteria_line(periods: Periods) -> str:
    front: str = f"앞 {periods.first_day} ~ {periods.split_day}"
    back: str = f"뒤 {periods.split_day} ~ {periods.last_day}"
    rule: str = f"뒤 구간 거래 {PASS_MIN_TRADES}건 이상, 비용을 뺀 평균 손익 0 초과"
    return f"판정 기준: {rule}. 기간: {front} / {back}"


def render_report(result: Validation, periods: Periods, screening: Screening) -> str:
    """보고서 HTML. 사용자가 브라우저로 연다."""
    judged: str = verdict_text(result)
    parts: list[str] = [
        f"<h1>과거 자료 검증: {html.escape(judged)}</h1>",
        f"<p>{html.escape(criteria_line(periods))}</p>",
        f"<p>고른 설정: {html.escape(result.chosen or '없음')}</p>",
        screening_section(screening),
        front_section(result),
    ]
    if result.chosen:
        chosen: BasisSettings = dict(CANDIDATES)[result.chosen]
        parts += [summary_section("뒤 구간 (판정)", result.back), adds_section(result, chosen)]
        parts.append(ranking_section(result.back))
    unmeasured: str = "".join(f"<li>{html.escape(u)}</li>" for u in UNMEASURED)
    parts.append(f"<h2>검증이 재지 못하는 것</h2><ul>{unmeasured}</ul>")
    return PAGE.format(body="".join(parts))


PAGE: str = """<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><title>과거 자료 검증</title>
<style>body{{font-family:sans-serif;max-width:960px;margin:2rem auto;padding:0 1rem}}
table{{border-collapse:collapse;margin:.5rem 0}}
td,th{{border:1px solid #ccc;padding:.25rem .5rem}}</style>
</head><body>{body}</body></html>
"""
