"""FastAPI 앱 조립."""

from pathlib import Path

from fastapi import APIRouter, FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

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


def create_app() -> FastAPI:
    app = FastAPI(title="krx-trade-scenario")
    app.include_router(router)
    app.add_middleware(SameNetworkOnly)

    # 빌드한 화면이 있으면 같은 주소에서 내준다. 개발 중에는 Vite 개발 서버를 쓴다.
    dist: Path = get_settings().frontend_dist
    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True), name="frontend")
    return app
