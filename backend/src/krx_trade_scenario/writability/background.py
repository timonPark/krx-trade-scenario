"""판정을 뒤에서 돌린다. 요청은 바로 답하고, 판정은 들어온 차례대로 이 줄에서 돈다.

줄은 이 프로세스의 메모리에만 있다. 서버를 다시 켜면 토스 키가 사라져 이어서 판정할 수 없으므로,
끝나지 않은 요청은 켤 때 작성 실패로 끝낸다 (end_cut_off_requests).
"""

import logging
import threading
import time
import traceback
from collections.abc import Callable
from functools import lru_cache
from queue import Queue

from sqlalchemy import Select, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from krx_trade_scenario.config import get_settings
from krx_trade_scenario.db import open_db_session
from krx_trade_scenario.writability.judging import (
    OpenSource,
    fail_request,
    find_request,
    is_unfinished,
    judge_request,
)
from krx_trade_scenario.writability.models import StrategyRequestRow

logger: logging.Logger = logging.getLogger(__name__)
Job = Callable[[], None]
# 저장소가 끊겨 작성 실패를 저장하지 못했을 때 다시 저장하기까지의 시간.
SAVE_AGAIN_SECONDS: float = 5.0


class JudgingQueue:
    """들어온 차례대로 돌리는 줄. 동시에 도는 수는 limit 을 넘지 않는다.

    ThreadPoolExecutor 를 쓰지 않는다: 서버를 끌 때 도는 판정이 끝나기를 기다린다.
    """

    def __init__(self, limit: int) -> None:
        self._jobs: Queue[Job] = Queue()
        for _ in range(limit):
            threading.Thread(target=self._work, name="judging", daemon=True).start()

    def add(self, job: Job) -> None:
        self._jobs.put(job)

    def wait_until_empty(self) -> None:
        """넣은 일이 모두 끝나기를 기다린다. 테스트가 쓴다."""
        self._jobs.join()

    def _work(self) -> None:
        while True:
            job: Job = self._jobs.get()
            try:
                job()
            except Exception as error:
                log_failure("판정을 끝내지 못했고 그 요청을 작성 불가로 바꾸지도 못했다", error)
            finally:
                self._jobs.task_done()


@lru_cache
def get_judging_queue() -> JudgingQueue:
    """서버를 켤 때 한 번 불러 만들어 둔다. 첫 요청 둘이 겹치면 lru_cache 는 둘을 만들 수 있다."""
    return JudgingQueue(get_settings().judging_limit)


def log_failure(message: str, error: Exception) -> None:
    """오류의 종류와 난 곳만 남긴다. 오류 메시지에는 비밀이 들 수 있어 적지 않는다."""
    places: str = "".join(traceback.format_tb(error.__traceback__))
    logger.error("%s: %s\n%s", message, type(error).__name__, places)


def judge_later(request: StrategyRequestRow, open_source: OpenSource) -> None:
    """그 요청의 판정을 줄 끝에 세운다."""
    account_id, request_id = request.account_id, request.id
    get_judging_queue().add(lambda: judge_saved_request(account_id, request_id, open_source))


def judge_saved_request(account_id: int, request_id: int, open_source: OpenSource) -> None:
    """판정한다. 응답은 이미 나갔으므로, 예상하지 못한 오류도 요청의 결과(작성 실패)로 남긴다."""
    try:
        with open_db_session() as db:
            request: StrategyRequestRow | None = find_request(db, account_id, request_id)
            if request is not None and is_unfinished(request):
                judge_request(db, request, open_source)
    except Exception as error:
        log_failure(f"전략 요청 {request_id} 의 판정이 오류로 끝났다", error)
        save_failure(account_id, request_id)


def save_failure(account_id: int, request_id: int) -> None:
    """작성 실패로 끝낸다. 저장소가 끊겨 있으면 이어질 때까지 다시 저장한다.

    그동안 줄이 멈추지만, 저장소 없이는 다음 요청도 판정할 수 없다.
    """
    while True:
        try:
            with open_db_session() as db:
                return fail_if_unfinished(db, find_request(db, account_id, request_id))
        except OperationalError:
            time.sleep(SAVE_AGAIN_SECONDS)


def fail_if_unfinished(db: Session, request: StrategyRequestRow | None) -> None:
    if request is not None and is_unfinished(request):
        fail_request(db, request)


def end_cut_off_requests() -> None:
    """서버가 꺼져 끊긴 판정을 작성 실패로 끝낸다. 서버를 켤 때, 요청을 받기 전에 부른다.

    사용자의 조회가 아니라 서버가 스스로 하는 정리라서 모든 계정의 요청을 본다.
    """
    left: Select[tuple[StrategyRequestRow]] = (
        select(StrategyRequestRow)
        .where(StrategyRequestRow.status == "judging")
        .order_by(StrategyRequestRow.id)
    )
    with open_db_session() as db:
        for request in db.scalars(left).all():
            fail_if_unfinished(db, request)
