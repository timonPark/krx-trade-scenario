"""전략 요청: 종목코드로 요청해 작성 가능 판정을 받고, 그 결과를 다시 읽는다."""

from dataclasses import asdict
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Path
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from krx_trade_scenario.api.auth import Refusal, Refused
from krx_trade_scenario.api.stock_code import StockCode
from krx_trade_scenario.api.stock_data import (
    LOGIN_REFUSALS,
    TOSS_REFUSALS,
    LoggedIn,
    MissingReason,
    SessionToss,
)
from krx_trade_scenario.db import get_db
from krx_trade_scenario.writability.judging import (
    RequestStatus,
    Stage,
    find_request,
    read_lines,
    request_strategy,
)
from krx_trade_scenario.writability.models import StrategyRequestRow
from krx_trade_scenario.writability.steps import LineResult, RejectionReason, StepName

router: APIRouter = APIRouter(prefix="/api/strategy-requests")
Db = Annotated[Session, Depends(get_db)]
# 저장소의 bigint 보다 큰 번호는 조회가 오류로 끝나므로 먼저 거절한다.
RequestId = Annotated[int, Path(ge=1, le=2**63 - 1)]


class Readiness(BaseModel):
    """전략을 요청할 수 있는가. 할 수 없으면 이 응답 대신 409 와 이유가 온다."""

    model_config = ConfigDict(frozen=True)

    ready: bool


class StrategyAsk(BaseModel):
    model_config = ConfigDict(frozen=True)

    stock_code: StockCode


class JudgedLine(BaseModel):
    """작성 불가 표의 한 줄: 항목, 결과, 값. 자료를 받지 못했으면 missing_reason 이 있다."""

    model_config = ConfigDict(frozen=True)

    item: StepName
    result: LineResult
    value: str | None
    missing_reason: MissingReason | None


class StrategyRequest(BaseModel):
    """전략 요청 하나. stage 는 판정중일 때만, reason 과 decided_at 은 판정이 끝났을 때만 있다.

    stock_name 은 토스에서 받지 못했거나 없는 종목이면 비어 있다. stock_themes 는 네이버
    증권의 테마이고, 받지 못했으면 null, 어느 테마에도 없으면 빈 목록이다.
    """

    model_config = ConfigDict(frozen=True)

    id: int
    stock_code: str
    stock_name: str | None
    stock_themes: list[str] | None
    status: RequestStatus
    stage: Stage | None
    reason: RejectionReason | None
    requested_at: datetime
    decided_at: datetime | None
    lines: list[JudgedLine]


def to_strategy_request(db: Session, row: StrategyRequestRow) -> StrategyRequest:
    return StrategyRequest(
        id=row.id,
        stock_code=row.stock_code,
        stock_name=row.stock_name,
        stock_themes=row.stock_themes,
        status=row.status,
        stage=row.stage,
        reason=row.reason,
        requested_at=row.requested_at,
        decided_at=row.decided_at,
        lines=[JudgedLine(**asdict(line)) for line in read_lines(db, row)],
    )


@router.get("/ready", responses=TOSS_REFUSALS)
def check_ready(toss: SessionToss) -> Readiness:
    """요청하기 전에 화면이 부른다. 토스 키가 없거나 다시 로그인해야 하면 409."""
    return Readiness(ready=True)


@router.post("", status_code=201, responses=TOSS_REFUSALS)
def ask_strategy(
    body: StrategyAsk, account: LoggedIn, toss: SessionToss, db: Db
) -> StrategyRequest:
    return to_strategy_request(db, request_strategy(db, account.id, body.stock_code, toss.key))


@router.get("/{request_id}", responses={**LOGIN_REFUSALS, 404: {"model": Refusal}})
def read_strategy_request(request_id: RequestId, account: LoggedIn, db: Db) -> StrategyRequest:
    """다른 계정의 요청도 없는 요청과 똑같이 404 다."""
    row: StrategyRequestRow | None = find_request(db, account.id, request_id)
    if row is None:
        raise Refused(404, "request_not_found")
    return to_strategy_request(db, row)
