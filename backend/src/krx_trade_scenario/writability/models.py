"""전략 요청 테이블."""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from krx_trade_scenario.db import Base


class StrategyRequestRow(Base):
    """전략 요청 하나와 지금 상태. 판정의 줄마다의 결과는 실행 기록(events)에 있다."""

    __tablename__ = "strategy_requests"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)
    stock_code: Mapped[str] = mapped_column(String(6))
    # 요청한 때의 종목 이름. 토스에서 받지 못했거나 없는 종목이면 비어 있다.
    stock_name: Mapped[str | None] = mapped_column(Text, default=None)
    # 요청한 날 그 종목이 들어 있던 네이버 증권의 테마. 받지 못했으면 NULL, 어느 테마에도 없으면 [].
    stock_themes: Mapped[list[str] | None] = mapped_column(JSONB(none_as_null=True), default=None)
    # judging(판정중), rejected(작성 불가), written(작성됨)
    status: Mapped[str] = mapped_column(Text)
    # 판정중일 때만: waiting_turn(차례 대기), 진행 중인 단계 이름, waiting_next(다음 단계 대기)
    stage: Mapped[str | None] = mapped_column(Text, default=None)
    # 작성 불가일 때만: writability/steps.py 의 RejectionReason
    reason: Mapped[str | None] = mapped_column(Text, default=None)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
