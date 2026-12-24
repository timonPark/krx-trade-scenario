"""FastAPI 앱 조립."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from krx_trade_scenario.accounts.service import AccountLocked
from krx_trade_scenario.accounts.session_toss import TossKeyLocked
from krx_trade_scenario.accounts.toss_key import TossKeyMissing, WrongPassword
from krx_trade_scenario.api import (
    auth,
    buying_power,
    connection,
    ip_check,
    stock_data,
    strategy_requests,
    toss_connection,
)
from krx_trade_scenario.api.access import SameNetworkOnly
from krx_trade_scenario.config import get_settings
from krx_trade_scenario.outbound import ServiceRefused, Unreachable
from krx_trade_scenario.writability.background import (
    end_cut_off_requests,
    get_judging_queue,
)

router = APIRouter(prefix="/api")


class Health(BaseModel):
    """서버가 살아 있는지와 시험 모드인지."""

    status: str
    dry_run: bool


@router.get("/health")
def health() -> Health:
    return Health(status="ok", dry_run=get_settings().dry_run)


async def answer_refusal(request: Request, error: Exception) -> JSONResponse:
    """거절(Refused)을 `{ reason }` 본문으로 바꾼다. 이 처리기는 Refused 에만 걸린다."""
    if not isinstance(error, auth.Refused):
        raise error
    return JSONResponse({"reason": error.reason}, status_code=error.status_code)


async def answer_locked(request: Request, error: Exception) -> JSONResponse:
    """잠긴 계정(AccountLocked)을 423 으로 바꾼다.

    로그인과 현재 비밀번호를 받는 모든 경로에 걸린다.
    """
    if not isinstance(error, AccountLocked):
        raise error
    body: auth.Locked = auth.Locked(reason="locked", retry_after_seconds=error.retry_after_seconds)
    return JSONResponse(body.model_dump(), status_code=423)


# 실패 예외를 `{ reason }` 응답으로 바꾸는 표. API 경로는 이 예외들을 잡지 않는다.
FIXED_FAILURES: dict[type[Exception], tuple[int, auth.RefusalReason]] = {
    WrongPassword: (403, "wrong_password"),
    TossKeyMissing: (409, "no_toss_key"),
    TossKeyLocked: (409, "toss_key_locked"),
    Unreachable: (502, "unreachable"),
}


def failure_answer(error: Exception) -> tuple[int, str]:
    """바깥 서비스의 거절은 닿지 못함이면 502, 그 밖은 422 이고 reason 은 그 이유다.

    처리기는 하위 클래스에도 불리므로 정확한 타입이 아니라 isinstance 로 찾는다.
    """
    if isinstance(error, ServiceRefused):
        return (502 if error.reason == "unreachable" else 422), error.reason
    for failure, answer in FIXED_FAILURES.items():
        if isinstance(error, failure):
            return answer
    raise error


async def answer_failure(request: Request, error: Exception) -> JSONResponse:
    """FIXED_FAILURES 와 ServiceRefused 의 예외를 상태 코드와 `{ reason }` 으로 바꾼다."""
    status_code, reason = failure_answer(error)
    return JSONResponse({"reason": reason}, status_code=status_code)


async def answer_invalid_request(request: Request, error: Exception) -> JSONResponse:
    """모양이 맞지 않는 요청을 422 `{ reason: "invalid_request" }` 로 바꾼다.

    기본 응답은 받은 입력을 그대로 돌려주므로, 토큰 같은 비밀이 응답에 다시 나오지 않게 한다.
    """
    if not isinstance(error, RequestValidationError):
        raise error
    return JSONResponse({"reason": "invalid_request"}, status_code=422)


@asynccontextmanager
async def prepare_server(app: FastAPI) -> AsyncIterator[None]:
    """요청을 받기 전에 할 일. 저장소에 닿지 못하면 서버가 뜨지 않는다."""
    end_cut_off_requests()
    get_judging_queue()
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="krx-trade-scenario", lifespan=prepare_server)
    app.include_router(router)
    app.include_router(auth.router)
    app.include_router(connection.router)
    app.include_router(toss_connection.router)
    app.include_router(ip_check.router)
    app.include_router(stock_data.router)
    app.include_router(buying_power.router)
    app.include_router(strategy_requests.router)
    app.add_exception_handler(auth.Refused, answer_refusal)
    app.add_exception_handler(AccountLocked, answer_locked)
    app.add_exception_handler(RequestValidationError, answer_invalid_request)
    for failure in (*FIXED_FAILURES, ServiceRefused):
        app.add_exception_handler(failure, answer_failure)
    app.add_middleware(SameNetworkOnly)

    # 빌드한 화면이 있으면 같은 주소에서 내준다. 개발 중에는 Vite 개발 서버를 쓴다.
    dist: Path = get_settings().frontend_dist
    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True), name="frontend")
    return app
