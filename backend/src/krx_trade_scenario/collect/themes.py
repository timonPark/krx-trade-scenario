"""종목이 들어 있는 네이버 증권의 테마 (docs/naver-api.md 10절).

네이버에는 종목 하나의 테마를 주는 경로가 없다. 테마마다의 종목을 모두 받아(테마 약 260개, 몇 초)
종목 → 테마로 뒤집고, DART 회사 목록처럼 하루 한 번만 받는다.
"""

import threading
from collections import defaultdict
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from krx_trade_scenario.collect.naver import (
    ListedStock,
    Theme,
    fetch_theme_stocks,
    fetch_themes,
)

# 네이버를 한꺼번에 부르는 수. 공식 API 가 아니라 한도를 모르므로 작게 둔다.
CONCURRENT_CALLS: int = 4

_themes: dict[str, list[str]] = {}
_themes_day: date | None = None
_themes_lock: threading.Lock = threading.Lock()


def themes_by_stock(
    themes: Sequence[Theme], members: Sequence[Sequence[ListedStock]]
) -> dict[str, list[str]]:
    """종목코드 → 테마 이름들. 종목이 적은 테마가 그 종목을 더 잘 말하므로 먼저 온다."""
    sizes: list[tuple[int, str, Sequence[ListedStock]]] = [
        (len(stocks), theme.name, stocks) for theme, stocks in zip(themes, members, strict=True)
    ]
    found: defaultdict[str, list[str]] = defaultdict(list)
    for _, name, stocks in sorted(sizes, key=lambda size: size[:2]):
        for stock in stocks:
            found[stock.code].append(name)
    return dict(found)


def download_themes() -> dict[str, list[str]]:
    """테마 하나라도 받지 못하면 ServiceRefused. 빠진 테마를 없는 것처럼 보이지 않게 한다."""
    themes: list[Theme] = fetch_themes()
    with ThreadPoolExecutor(CONCURRENT_CALLS) as pool:
        members: list[list[ListedStock]] = list(
            pool.map(fetch_theme_stocks, [theme.number for theme in themes])
        )
    return themes_by_stock(themes, members)


def themes_of(stock_code: str, today: date) -> list[str]:
    """그 종목의 테마 이름들. 어느 테마에도 없으면 빈 목록, 받지 못하면 ServiceRefused."""
    global _themes, _themes_day
    with _themes_lock:
        if _themes_day != today:
            _themes = download_themes()
            _themes_day = today
        return list(_themes.get(stock_code, []))


def forget_themes() -> None:
    """테스트가 날마다 새로 받는 것을 흉내 낼 때 쓴다."""
    global _themes_day
    with _themes_lock:
        _themes_day = None
