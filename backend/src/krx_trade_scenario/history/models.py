"""실행 기록 테이블."""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from krx_trade_scenario.db import Base


class EventRow(Base):
    """일어난 일 하나. 추가만 한다: 고치거나 지우면 저장소의 트리거가 거절한다."""

    __tablename__ = "events"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)
    # 전략을 요청해서 생긴 일이면 그 요청. 작성 불가는 전략 없이 요청에만 걸린다.
    request_id: Mapped[int | None] = mapped_column(
        ForeignKey("strategy_requests.id"), index=True, default=None
    )
    # strategies 테이블은 #171 이 만든다. 외래 키도 그때 건다.
    strategy_id: Mapped[int | None] = mapped_column(BigInteger, default=None)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    kind: Mapped[str] = mapped_column(Text)
    actor: Mapped[str] = mapped_column(Text)
    content: Mapped[dict[str, object]] = mapped_column(JSONB)
