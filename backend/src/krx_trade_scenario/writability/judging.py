"""전략 요청을 저장하고 판정 단계를 차례로 돌린다. 요청, 단계마다의 결과, 작성 불가를 기록한다.

언제 어느 스레드에서 도는지는 background.py 가 정한다.
"""

from collections.abc import Callable, Sequence
from dataclasses import asdict
from datetime import UTC, date, datetime
from typing import Any, Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from krx_trade_scenario.broker.toss import fetch_stock_name
from krx_trade_scenario.collect.indicators import KST
from krx_trade_scenario.collect.themes import themes_of
from krx_trade_scenario.history.events import add_event, list_request_events
from krx_trade_scenario.history.models import EventRow
from krx_trade_scenario.outbound import ServiceRefused
from krx_trade_scenario.writability.models import StrategyRequestRow
from krx_trade_scenario.writability.steps import (
    STEPS,
    JudgmentData,
    JudgmentLine,
    JudgmentSource,
    JudgmentStep,
    RejectionReason,
    StepName,
    StepOutcome,
)

# 판정중, 작성 불가, 작성됨
RequestStatus = Literal["judging", "rejected", "written"]
# 판정중인 요청이 있는 단계. waiting_turn 은 차례 대기, waiting_next 는 다음 단계 대기.
Stage = StepName | Literal["waiting_turn", "waiting_next"]


# 단계마다 불러 그때의 토스 키를 꺼낸다. 로그아웃해 키가 지워졌으면 None.
OpenSource = Callable[[], JudgmentSource | None]


def judge_request(db: Session, request: StrategyRequestRow, open_source: OpenSource) -> None:
    """저장된 요청을 판정한다. 모든 단계를 통과하면 판정중(다음 단계 대기)으로 남는다."""
    enter_stage(db, request, STEPS[0].name)  # 이름과 테마를 받는 동안 차례 대기로 보이지 않게
    describe_stock(db, request, open_source())
    run_steps(db, request, open_source, STEPS)


def open_request(
    db: Session, account_id: int, stock_code: str, now: datetime
) -> StrategyRequestRow:
    """요청을 저장한다. 판정은 아직 시작하지 않았다 (차례 대기)."""
    request: StrategyRequestRow = StrategyRequestRow(
        account_id=account_id,
        stock_code=stock_code,
        status="judging",
        stage="waiting_turn",
        requested_at=now,
    )
    db.add(request)
    db.flush()  # 실행 기록이 가리킬 id 를 받는다
    add_event(db, account_id, request.id, "strategy_requested", "user", {"stock_code": stock_code})
    db.commit()
    return request


def describe_stock(db: Session, request: StrategyRequestRow, source: JudgmentSource | None) -> None:
    """화면이 무슨 종목인지 보이게 이름과 테마를 남긴다. 판정 기준이 아니라 못 받아도 판정한다."""
    if source is None:
        return
    code: str = request.stock_code
    today: date = source.asked_at.astimezone(KST).date()
    request.stock_name = value_or_none(lambda: fetch_stock_name(source.toss_key, code))
    request.stock_themes = value_or_none(lambda: themes_of(code, today))
    db.commit()


def value_or_none[T](fetch: Callable[[], T]) -> T | None:
    try:
        return fetch()
    except ServiceRefused:
        return None


def run_steps(
    db: Session,
    request: StrategyRequestRow,
    open_source: OpenSource,
    steps: Sequence[JudgmentStep],
) -> None:
    """차례로 판정하고, 한 단계라도 어긋나면 남은 단계는 보지 않고 작성 불가로 끝낸다.

    그 사이 로그아웃해 토스 키를 꺼낼 수 없으면 작성 실패다.
    """
    data: JudgmentData = JudgmentData()
    for index, step in enumerate(steps):
        enter_stage(db, request, step.name)
        source: JudgmentSource | None = open_source()
        if source is None:
            return fail_request(db, request)
        outcome: StepOutcome = step.judge(source, data)
        record_line(db, request, outcome.line)
        if outcome.rejection is not None:
            reject(db, request, outcome.rejection, [left.name for left in steps[index + 1 :]])
            return
        data = outcome.data
    enter_stage(db, request, "waiting_next")


def enter_stage(db: Session, request: StrategyRequestRow, stage: Stage) -> None:
    request.stage = stage
    db.commit()


def record_line(db: Session, request: StrategyRequestRow, line: JudgmentLine) -> None:
    add_event(db, request.account_id, request.id, "step_judged", "checker", asdict(line))


def reject(
    db: Session, request: StrategyRequestRow, reason: RejectionReason, not_checked: list[StepName]
) -> None:
    """작성 불가로 끝낸다. 상태와 실행 기록을 함께 저장한다."""
    request.status = "rejected"
    request.stage = None
    request.reason = reason
    request.decided_at = datetime.now(UTC)
    content: dict[str, object] = {"reason": reason, "not_checked": not_checked}
    add_event(db, request.account_id, request.id, "request_rejected", "checker", content)
    db.commit()


def is_unfinished(request: StrategyRequestRow) -> bool:
    """아직 돌 판정이 남았는가. 다음 단계 대기는 지금 있는 단계를 모두 마친 것이라 아니다."""
    return request.status == "judging" and request.stage != "waiting_next"


def fail_request(db: Session, request: StrategyRequestRow) -> None:
    """끊긴 판정을 작성 불가(작성 실패)로 끝낸다. 결과가 남지 않은 단계는 "보지 않음"이다."""
    judged: set[str] = {line.item for line in read_lines(db, request)}
    left: list[StepName] = [step.name for step in STEPS if step.name not in judged]
    reject(db, request, "writing_failed", left)


def find_latest_request(db: Session, account_id: int) -> StrategyRequestRow | None:
    """그 계정이 가장 최근에 한 요청. 요청한 적이 없으면 None."""
    return db.scalars(
        select(StrategyRequestRow)
        .where(StrategyRequestRow.account_id == account_id)
        .order_by(StrategyRequestRow.id.desc())
        .limit(1)
    ).one_or_none()


def find_request(db: Session, account_id: int, request_id: int) -> StrategyRequestRow | None:
    """그 계정의 요청. 없거나 다른 계정의 것이면 None."""
    return db.scalars(
        select(StrategyRequestRow).where(
            StrategyRequestRow.id == request_id, StrategyRequestRow.account_id == account_id
        )
    ).one_or_none()


def read_lines(db: Session, request: StrategyRequestRow) -> list[JudgmentLine]:
    """실행 기록에서 만든 판정 표. 보지 않은 단계가 맨 뒤에 온다."""
    events: list[EventRow] = list_request_events(db, request.account_id, request.id)
    return [line for event in events for line in lines_of(event)]


def lines_of(event: EventRow) -> list[JudgmentLine]:
    content: dict[str, Any] = event.content
    if event.kind == "step_judged":
        return [JudgmentLine(**content)]
    if event.kind == "request_rejected":
        return [JudgmentLine(name, "not_checked") for name in content["not_checked"]]
    return []
