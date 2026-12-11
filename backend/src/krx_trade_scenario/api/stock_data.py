"""종목 자료: 종목코드 하나로 모은 자료. 이 단계는 현재가를 채우고, 뒤의 이슈가 칸을 더한다.

로그인할 때 풀어 둔 토스 키로 부르므로 비밀번호를 묻지 않는다. 받지 못한 항목은 0 이나 빈 값으로
채우지 않고 missing 에 이유와 함께 적는다.
"""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Path
from pydantic import BaseModel

from krx_trade_scenario.accounts.toss_key import UnlockedToss
from krx_trade_scenario.api.auth import Refusal, require_session_toss
from krx_trade_scenario.broker.toss import TossPrice, TossRefused, fetch_price

router: APIRouter = APIRouter(prefix="/api/stocks")
StockCode = Annotated[str, Path(pattern=r"^[0-9]{6}$")]


class StockPrice(BaseModel):
    """현재가(원)와 토스가 그 값을 낸 시각."""

    price: int
    at: datetime


class MissingItem(BaseModel):
    """받지 못한 항목과 이유. 이유는 토스 실패의 이름이다 (예: unreachable, stock_not_found)."""

    item: str
    reason: str


class StockData(BaseModel):
    stock_code: str
    price: StockPrice | None
    missing: list[MissingItem]


@router.get(
    "/{stock_code}/data",
    responses={
        401: {"model": Refusal},
        403: {"model": Refusal},
        409: {"model": Refusal},
        422: {"model": Refusal},
    },
)
def read_stock_data(
    stock_code: StockCode, toss: Annotated[UnlockedToss, Depends(require_session_toss)]
) -> StockData:
    try:
        quoted: TossPrice = fetch_price(toss.key, stock_code)
    except TossRefused as error:
        missing: MissingItem = MissingItem(item="price", reason=error.reason)
        return StockData(stock_code=stock_code, price=None, missing=[missing])
    price: StockPrice = StockPrice(price=quoted.price, at=quoted.at)
    return StockData(stock_code=stock_code, price=price, missing=[])
