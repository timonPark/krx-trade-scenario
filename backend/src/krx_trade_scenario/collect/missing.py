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
