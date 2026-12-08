"""저장소 연결과 모델의 바탕 클래스."""

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session

from krx_trade_scenario.config import get_settings


class Base(DeclarativeBase):
    """모든 테이블 모델이 물려받는다. Alembic 이 이 metadata 를 본다."""


@lru_cache
def get_engine() -> Engine:
    return create_engine(get_settings().database_url, pool_pre_ping=True)


def open_db_session() -> Session:
    return Session(get_engine(), expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """FastAPI 의존성: 요청 하나 동안 쓰는 저장소 연결."""
    with open_db_session() as session:
        yield session
