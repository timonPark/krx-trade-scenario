"""받지 못한 항목. 종목 자료를 모으는 함수가 값과 함께 돌려준다.

받지 못한 것은 0 이나 빈 값으로 채우지 않고 (항목, 이유) 로 남긴다. 항목은 price, daily, 지표 이름
(ma120 등), flows, name, financials, financials.2026Q3, financials.2026Q3.revenue, disclosures 다.
이유는 토스 실패의 이름, too_few_candles, DART 의 이유(collect/dart.py),
네이버의 이유(collect/naver.py)다.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Missing:
    item: str
    reason: str


PRICE: str = "price"
DAILY: str = "daily"
FLOWS: str = "flows"
NAME: str = "name"
DART: str = "dart"
FINANCIALS: str = "financials"
DISCLOSURES: str = "disclosures"


def financial_item(quarter_label: str, value: str | None = None) -> str:
    """financials.<분기> 또는 financials.<분기>.<값>. 분기는 2026Q3 처럼 쓴다."""
    item: str = f"{FINANCIALS}.{quarter_label}"
    return f"{item}.{value}" if value is not None else item


def is_at_or_below(missing_item: str, wanted: str) -> bool:
    return missing_item == wanted or missing_item.startswith(f"{wanted}.")


def reason_for(missing: list[Missing], *items: str) -> Missing | None:
    """items 가운데 하나이거나 그 아래 항목인 것 가운데 목록에서 먼저 나오는 것. 없으면 None."""
    return next((m for m in missing if any(is_at_or_below(m.item, i) for i in items)), None)


def exact_reason(missing: list[Missing], item: str) -> Missing | None:
    """이름이 정확히 item 인 것. 아래 항목은 보지 않는다."""
    return next((m for m in missing if m.item == item), None)
