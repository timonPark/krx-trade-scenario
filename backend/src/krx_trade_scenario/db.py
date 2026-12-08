"""저장소 연결과 모델의 바탕 클래스."""

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase

from krx_trade_scenario.config import get_settings


class Base(DeclarativeBase):
    """모든 테이블 모델이 물려받는다. Alembic 이 이 metadata 를 본다."""


def make_engine() -> Engine:
    return create_engine(get_settings().database_url, pool_pre_ping=True)
