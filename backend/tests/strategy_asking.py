"""전략을 요청하고, 뒤에서 도는 판정이 끝나기를 기다리는 테스트 도구."""

import time
from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient
from httpx import Response

WAIT_SECONDS: float = 10.0


def ask(client: TestClient, stock_code: str = "068270") -> Response:
    return client.post("/api/strategy-requests", json={"stock_code": stock_code})


def read(client: TestClient, request_id: int) -> dict[str, Any]:
    return client.get(f"/api/strategy-requests/{request_id}").json()


def is_finished(body: dict[str, Any]) -> bool:
    """더 돌 판정이 없는가: 끝났거나 다음 단계 대기."""
    return body["status"] != "judging" or body["stage"] == "waiting_next"


def read_when(
    client: TestClient, request_id: int, ready: Callable[[dict[str, Any]], bool]
) -> dict[str, Any]:
    """그 요청이 ready 가 될 때까지 다시 읽는다. 되지 않으면 마지막으로 읽은 것과 함께 실패한다."""
    deadline: float = time.monotonic() + WAIT_SECONDS
    body: dict[str, Any] = read(client, request_id)
    while not ready(body):
        assert time.monotonic() < deadline, body
        time.sleep(0.01)
        body = read(client, request_id)
    return body


def judged(client: TestClient, stock_code: str = "068270") -> dict[str, Any]:
    """요청하고 판정이 끝난 뒤의 상태."""
    return read_when(client, ask(client, stock_code).json()["id"], is_finished)
