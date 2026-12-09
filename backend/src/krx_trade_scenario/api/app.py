"""FastAPI 앱 조립."""

from pathlib import Path

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from krx_trade_scenario.accounts.service import AccountLocked
from krx_trade_scenario.api import auth
from krx_trade_scenario.api.access import SameNetworkOnly
from krx_trade_scenario.config import get_settings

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


def create_app() -> FastAPI:
    app = FastAPI(title="krx-trade-scenario")
    app.include_router(router)
    app.include_router(auth.router)
    app.add_exception_handler(auth.Refused, answer_refusal)
    app.add_exception_handler(AccountLocked, answer_locked)
    app.add_middleware(SameNetworkOnly)

    # 빌드한 화면이 있으면 같은 주소에서 내준다. 개발 중에는 Vite 개발 서버를 쓴다.
    dist: Path = get_settings().frontend_dist
    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True), name="frontend")
    return app
