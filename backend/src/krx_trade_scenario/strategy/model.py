"""전략의 데이터 표현 (docs/TRD.md 5장).

전략은 규칙의 목록이고, 규칙 하나는 "조건들이 모두 맞으면 행동 하나"다.

모델은 값의 모양만 검사한다. 전략이 반드시 갖는 것은 validation.strategy_problems 가 본다.
"""

from fractions import Fraction
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

# 판정 시점: 장중(1분마다 현재가), 장 마감(15:19 현재가를 그날 종가로),
# 장 시작(그날 처음 확인할 때), 하루 한 번.
Timing = Literal["intraday", "close", "open", "daily"]
# 비교: 이상, 이하, 초과, 미만.
Comparison = Literal["gte", "lte", "gt", "lt"]
# 규칙의 역할. 검증과 "같은 확인에서 매수와 매도가 맞으면 매도만" 판정이 쓴다.
Role = Literal[
    "entry",
    "add",
    "stop_loss",
    "target",
    "final_target",
    "time_exit",
    "raise_stop",
    "notify",
    "stop_strategy",
]
IndicatorName = Literal["ma5", "ma20", "ma60", "ma120", "rsi14", "atr14"]
# 재무 값: collect/financials.py VALUE_NAMES 의 이름과 영업이익률(%).
FinancialItem = Literal[
    "revenue",
    "operating_income",
    "net_income",
    "receivables",
    "operating_cash_flow",
    "operating_margin",
]
Positive = Annotated[int, Field(gt=0)]


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class StopPrice(Frozen):
    """지금 손절 가격 − minus 원. 손절선 변경이 바꾸는 값을 가리킨다."""

    kind: Literal["stop_price"] = "stop_price"
    minus: Annotated[int, Field(ge=0)] = 0


# 가격 조건이 견주는 값: 고정 가격(원) 또는 지금 손절 가격.
PriceTarget = Positive | StopPrice


class PriceRange(Frozen):
    """현재가가 low~high 안 (두 끝 포함)."""

    kind: Literal["price_range"] = "price_range"
    low: Positive
    high: Positive

    @model_validator(mode="after")
    def low_not_above_high(self) -> "PriceRange":
        if self.low > self.high:
            raise ValueError(f"가격 범위가 뒤집혔다: {self.low}~{self.high}")
        return self


class Price(Frozen):
    kind: Literal["price"] = "price"
    op: Comparison
    target: PriceTarget


class Close(Frozen):
    """오늘 종가(15:19 의 현재가)."""

    kind: Literal["close"] = "close"
    op: Comparison
    target: PriceTarget


class CloseStreak(Frozen):
    """오늘을 포함해 days 거래일 연속 종가가 price 이상(gte) 또는 초과(gt)."""

    kind: Literal["close_streak"] = "close_streak"
    op: Literal["gte", "gt"]
    price: Positive
    days: Positive


class Volume(Frozen):
    """오늘 거래량(15:19 까지)이 shares 주 이상."""

    kind: Literal["volume"] = "volume"
    shares: Positive


class Indicator(Frozen):
    """지표 값. on 이 streak_start 면 같은 규칙의 연속 종가 조건이 시작된 날(돌파일)의 값."""

    kind: Literal["indicator"] = "indicator"
    name: IndicatorName
    op: Comparison
    value: float
    on: Literal["today", "streak_start"] = "today"


class Financial(Frozen):
    """최근 분기의 재무 값. basis 는 분기 단독(standalone) 또는 연초부터 누적(cumulative)."""

    kind: Literal["financial"] = "financial"
    item: FinancialItem
    op: Literal["gte", "lt"]
    value: float
    basis: Literal["standalone", "cumulative"] = "standalone"


class FinancialVsYearAgo(Frozen):
    """최근 분기 단독 값이 전년 같은 분기 단독 값 이상(gte) 또는 미만(lt)."""

    kind: Literal["financial_vs_year_ago"] = "financial_vs_year_ago"
    item: FinancialItem
    op: Literal["gte", "lt"]


class CashConversionWorse(Frozen):
    """이익의 현금 전환이 나빠짐 (docs/TRD.md 5장 조건 표)."""

    kind: Literal["cash_conversion_worse"] = "cash_conversion_worse"


class NetSellStreak(Frozen):
    kind: Literal["net_sell_streak"] = "net_sell_streak"
    investor: Literal["foreign", "institution"]
    days: Positive


class Disclosure(Frozen):
    """승인 뒤 나온 공시: 최대주주 지분 변동, 또는 제목에 "정정"이 든 정기공시."""

    kind: Literal["disclosure"] = "disclosure"
    type: Literal["largest_holder_change", "periodic_correction"]


class DaysSinceApproval(Frozen):
    kind: Literal["days_since_approval"] = "days_since_approval"
    days: Positive


class DaysSinceRule(Frozen):
    """규칙 rule 이 실행된 뒤 days 거래일이 지남 (실행일 다음 날부터 오늘까지 센 거래일 ≥ days)."""

    kind: Literal["days_since_rule"] = "days_since_rule"
    rule: str
    days: Positive


Condition = Annotated[
    PriceRange
    | Price
    | Close
    | CloseStreak
    | Volume
    | Indicator
    | Financial
    | FinancialVsYearAgo
    | CashConversionWorse
    | NetSellStreak
    | Disclosure
    | DaysSinceApproval
    | DaysSinceRule,
    Field(discriminator="kind"),
]


class BuyUpTo(Frozen):
    """투입 금액의 weight 가 될 때까지 지정가(그때의 현재가) 매수."""

    kind: Literal["buy_up_to"] = "buy_up_to"
    weight: Fraction


class SellAdded(Frozen):
    """진입 뒤 더 산 수량만 price 지정가로 매도."""

    kind: Literal["sell_added"] = "sell_added"
    price: Positive


class SellPart(Frozen):
    kind: Literal["sell_part"] = "sell_part"
    percent: Annotated[int, Field(gt=0, lt=100)]
    price: Positive


class SellAll(Frozen):
    """전량 매도. price 가 있으면 그 지정가(목표), 없으면 시장가(손절)."""

    kind: Literal["sell_all"] = "sell_all"
    price: Positive | None = None


class RaiseStop(Frozen):
    """지금 손절 가격을 price 로 올린다. 낮추지는 않는다."""

    kind: Literal["raise_stop"] = "raise_stop"
    price: Positive


class StopStrategy(Frozen):
    kind: Literal["stop_strategy"] = "stop_strategy"
    reason: str


class Notify(Frozen):
    kind: Literal["notify"] = "notify"
    message: str


Action = Annotated[
    BuyUpTo | SellAdded | SellPart | SellAll | RaiseStop | StopStrategy | Notify,
    Field(discriminator="kind"),
]


class Rule(Frozen):
    """after 는 선행 규칙(하나라도 실행됐으면 판정한다).

    blocked_by 는 막는 규칙(실행됐으면 더 판정하지 않는다).
    """

    name: str
    role: Role
    timing: Timing
    conditions: list[Condition]
    action: Action
    once: bool = False
    after: list[str] = []
    blocked_by: list[str] = []


class Strategy(Frozen):
    # 한국거래소 종목코드는 6자리 숫자·영문 대문자다 (00680K 등, docs/naver-api.md 8절).
    stock_code: Annotated[str, Field(pattern=r"^[0-9A-Z]{6}$")]
    # 기간(거래일 수). 첫 매수가 체결된 날을 1일째로 센다 (REQUIREMENTS 6장).
    period_days: Positive
    initial_stop: Positive
    rules: list[Rule]
