"""작성 가능 판정의 단계 목록. 단계마다 작성 불가 표의 한 줄을 낸다.

단계를 더하는 자리는 STEPS 다. 단계는 앞 단계가 모은 자료(JudgmentData)를 받고, 자기가 받은 자료를
더해 다음 단계로 넘긴다. 저장과 상태 변경은 judging.py 가 한다.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Literal

from krx_trade_scenario.accounts.toss_key import TossKey
from krx_trade_scenario.broker.toss import TossCandle
from krx_trade_scenario.collect.missing import DAILY, Missing, exact_reason
from krx_trade_scenario.collect.stock import read_daily

# REQUIREMENTS 6장 "작성 가능 판정 기준"
MIN_TRADING_DAYS: int = 120
StepName = Literal["stock_code", "daily_count"]
# 통과, 탈락, 자료 없음(받지 못해 판정하지 못함), 보지 않음(앞 단계에서 멈춤)
LineResult = Literal["passed", "failed", "missing", "not_checked"]
# writing_failed(작성 실패)는 판정이 도중에 끊기면 judging.py 가 쓴다. 지금 있는 단계는 내지 않는다.
RejectionReason = Literal["stock_not_found", "few_trading_days", "no_data", "writing_failed"]


@dataclass(frozen=True)
class JudgmentLine:
    """작성 불가 표의 한 줄: 항목, 결과, 값. 자료를 받지 못했으면 값 대신 그 이유가 있다."""

    item: StepName
    result: LineResult
    value: str | None = None
    missing_reason: str | None = None


@dataclass(frozen=True)
class JudgmentSource:
    """자료를 받는 데 쓰는 것. 토스 키가 있으므로 저장하거나 기록하지 않는다."""

    stock_code: str
    toss_key: TossKey = field(repr=False)
    asked_at: datetime


@dataclass(frozen=True)
class JudgmentData:
    """단계들이 모은 판정 자료. daily 는 끝난 일봉, 오래된 것부터."""

    daily: tuple[TossCandle, ...] = ()


@dataclass(frozen=True)
class StepOutcome:
    """단계 하나의 결과. rejection 이 있으면 그 사유로 작성 불가다."""

    line: JudgmentLine
    data: JudgmentData
    rejection: RejectionReason | None = None


@dataclass(frozen=True)
class JudgmentStep:
    name: StepName
    judge: Callable[[JudgmentSource, JudgmentData], StepOutcome]


def judge_stock_code(source: JudgmentSource, data: JudgmentData) -> StepOutcome:
    """일봉을 받아 토스에 있는 종목인지 본다."""
    candles, _, missing = read_daily(source.toss_key, source.stock_code, source.asked_at)
    return judge_daily_answer(candles, exact_reason(missing, DAILY), data)


def judge_daily_answer(
    candles: Sequence[TossCandle], refused: Missing | None, data: JudgmentData
) -> StepOutcome:
    """일봉을 받았으면 토스에 있는 종목이다. 받은 일봉은 다음 단계가 쓴다."""
    if refused is not None:
        return refuse_stock_code(refused.reason, data)
    line: JudgmentLine = JudgmentLine("stock_code", "passed", "토스증권에 있는 종목")
    return StepOutcome(line, replace(data, daily=tuple(candles)))


def refuse_stock_code(reason: str, data: JudgmentData) -> StepOutcome:
    if reason == "stock_not_found":
        line: JudgmentLine = JudgmentLine("stock_code", "failed", "토스증권에 없는 종목")
        return StepOutcome(line, data, "stock_not_found")
    return StepOutcome(
        JudgmentLine("stock_code", "missing", missing_reason=reason), data, "no_data"
    )


def judge_daily_count(source: JudgmentSource, data: JudgmentData) -> StepOutcome:
    """끝난 일봉이 120거래일 이상인가. 토스가 일봉을 200개까지만 주므로 통과한 값은 "확인"이다."""
    count: int = len(data.daily)
    if count < MIN_TRADING_DAYS:
        short: str = f"{count}거래일 ({MIN_TRADING_DAYS}거래일 이상이어야 함)"
        return StepOutcome(JudgmentLine("daily_count", "failed", short), data, "few_trading_days")
    enough: str = f"최근 {count}거래일 확인 ({MIN_TRADING_DAYS}거래일 이상)"
    return StepOutcome(JudgmentLine("daily_count", "passed", enough), data)


STEPS: tuple[JudgmentStep, ...] = (
    JudgmentStep("stock_code", judge_stock_code),
    JudgmentStep("daily_count", judge_daily_count),
)
