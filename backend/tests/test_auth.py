from collections.abc import Callable
from datetime import timedelta
from pathlib import Path

import pytest
import time_machine
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts import service
from krx_trade_scenario.accounts.models import AccountRow, SessionRow
from krx_trade_scenario.api.app import create_app
from krx_trade_scenario.api.auth import PUBLIC_API_PATHS, require_account
from krx_trade_scenario.config import get_settings
from tests.conftest import TEST_PASSWORD


def log_in(client: TestClient, login_id: str, password: str = TEST_PASSWORD) -> Response:
    return client.post("/api/auth/login", json={"login_id": login_id, "password": password})


def session_cookie_header(response: Response) -> str:
    return next(
        v for k, v in response.headers.multi_items() if k == "set-cookie" and "krx_session=" in v
    )


def test_login_returns_account_and_sets_session_cookie(
    client: TestClient, make_account: Callable[..., AccountRow]
) -> None:
    row: AccountRow = make_account("jiho")

    response: Response = log_in(client, "jiho")

    assert response.status_code == 200
    assert response.json() == {"id": row.id, "login_id": "jiho", "role": "user"}
    attributes: list[str] = cookie_attributes(response)
    assert "httponly" in attributes
    assert "samesite=strict" in attributes
    assert "secure" not in attributes


def cookie_attributes(response: Response) -> list[str]:
    """Set-Cookie 의 값 뒤에 붙은 속성들 (소문자)."""
    return [part.strip().lower() for part in session_cookie_header(response).split(";")[1:]]


def test_session_cookie_is_secure_when_served_over_https(
    client: TestClient,
    make_account: Callable[..., AccountRow],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    for name in ("cert", "key"):
        (tmp_path / f"{name}.pem").write_text("가짜")
    monkeypatch.setenv("KRX_TLS_CERT_FILE", str(tmp_path / "cert.pem"))
    monkeypatch.setenv("KRX_TLS_KEY_FILE", str(tmp_path / "key.pem"))
    get_settings.cache_clear()
    make_account("jiho")

    assert "secure" in cookie_attributes(log_in(client, "jiho"))


def test_account_suspended_after_login_is_refused(
    logged_in: Callable[..., TestClient], db: Session
) -> None:
    client: TestClient = logged_in()
    db.execute(update(AccountRow).values(suspended=True))
    db.commit()

    response: Response = client.get("/api/auth/me")

    assert response.status_code == 403
    assert response.json() == {"reason": "suspended"}


def test_wrong_password_and_unknown_login_id_get_the_same_answer(
    client: TestClient, make_account: Callable[..., AccountRow]
) -> None:
    make_account("jiho")

    wrong_password: Response = log_in(client, "jiho", "틀린-비밀번호-0000")
    unknown_id: Response = log_in(client, "nobody")

    assert wrong_password.status_code == unknown_id.status_code == 401
    assert wrong_password.json() == unknown_id.json() == {"reason": "wrong_credentials"}
    assert "set-cookie" not in wrong_password.headers


def test_suspended_account_cannot_log_in(
    client: TestClient, make_account: Callable[..., AccountRow]
) -> None:
    make_account("jiho", suspended=True)

    response: Response = log_in(client, "jiho")

    assert response.status_code == 403
    assert response.json() == {"reason": "suspended"}


def test_me_answers_logged_in_account(logged_in: Callable[..., TestClient]) -> None:
    client: TestClient = logged_in("admin", role="admin")

    response: Response = client.get("/api/auth/me")

    assert response.status_code == 200
    assert response.json()["login_id"] == "admin"
    assert response.json()["role"] == "admin"


def test_me_without_login_is_401(client: TestClient) -> None:
    response: Response = client.get("/api/auth/me")

    assert response.status_code == 401
    assert response.json() == {"reason": "not_logged_in"}


def test_session_ends_at_logout(logged_in: Callable[..., TestClient]) -> None:
    client: TestClient = logged_in()
    cookie: str = client.cookies["krx_session"]

    assert client.post("/api/auth/logout").status_code == 204
    client.cookies.set("krx_session", cookie)

    assert client.get("/api/auth/me").status_code == 401


def test_session_expires_after_12_hours(logged_in: Callable[..., TestClient]) -> None:
    with time_machine.travel("2026-12-08 09:00 +0900", tick=False) as traveller:
        client: TestClient = logged_in()
        traveller.shift(timedelta(hours=11, minutes=59))
        assert client.get("/api/auth/me").status_code == 200
        traveller.shift(timedelta(minutes=2))
        assert client.get("/api/auth/me").status_code == 401


def test_login_survives_server_restart(logged_in: Callable[..., TestClient]) -> None:
    cookie: str = logged_in().cookies["krx_session"]
    restarted: TestClient = TestClient(create_app(), client=("127.0.0.1", 50000))
    restarted.cookies.set("krx_session", cookie)

    assert restarted.get("/api/auth/me").status_code == 200


def test_database_keeps_only_a_keyed_hash_of_the_session_token(
    logged_in: Callable[..., TestClient], db: Session
) -> None:
    cookie: str = logged_in().cookies["krx_session"]

    stored: list[str] = list(db.scalars(select(SessionRow.id)))

    assert len(stored) == 1
    assert cookie not in stored[0]


def test_forged_cookie_is_401(client: TestClient, make_account: Callable[..., AccountRow]) -> None:
    make_account("jiho")
    client.cookies.set("krx_session", "made-up-session-token")

    assert client.get("/api/auth/me").status_code == 401


def test_each_session_answers_only_its_own_account(logged_in: Callable[..., TestClient]) -> None:
    jiho: TestClient = logged_in("jiho")
    mina: TestClient = logged_in("mina")

    assert jiho.get("/api/auth/me").json()["login_id"] == "jiho"
    assert mina.get("/api/auth/me").json()["login_id"] == "mina"


def test_logging_out_one_account_keeps_the_other(logged_in: Callable[..., TestClient]) -> None:
    jiho: TestClient = logged_in("jiho")
    mina: TestClient = logged_in("mina")

    jiho.post("/api/auth/logout")

    assert jiho.get("/api/auth/me").status_code == 401
    assert mina.get("/api/auth/me").status_code == 200


def test_logout_clears_the_cookie_and_works_without_one(client: TestClient) -> None:
    response: Response = client.post("/api/auth/logout")

    assert response.status_code == 204
    assert 'krx_session=""' in session_cookie_header(response)
    assert "max-age=0" in cookie_attributes(response)


def test_changing_the_session_secret_ends_every_session(
    logged_in: Callable[..., TestClient], monkeypatch: pytest.MonkeyPatch
) -> None:
    client: TestClient = logged_in()
    monkeypatch.setenv("KRX_SESSION_SECRET", "another-session-secret-0123456789abcdef")
    get_settings.cache_clear()

    assert client.get("/api/auth/me").status_code == 401


def test_login_id_is_trimmed(client: TestClient, make_account: Callable[..., AccountRow]) -> None:
    make_account("jiho")

    assert log_in(client, "  jiho ").status_code == 200


def test_unknown_login_id_still_checks_a_password(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """없는 아이디도 비밀번호 비교를 한 번 해서, 응답 시간으로 아이디가 있는지 드러나지 않는다."""
    checked: list[str] = []
    original: Callable[[str, str], bool] = service.password_matches

    def count_check(password_hash: str, password: str) -> bool:
        checked.append(password)
        return original(password_hash, password)

    monkeypatch.setattr(service, "password_matches", count_check)

    log_in(client, "nobody", "아무-비밀번호-1234")

    assert checked == ["아무-비밀번호-1234"]


def test_every_api_path_except_public_ones_requires_login() -> None:
    """새 경로를 만들며 require_account 를 빠뜨리면 이 테스트가 실패한다."""
    for route in create_app().routes:
        if not isinstance(route, APIRoute) or route.path in PUBLIC_API_PATHS:
            continue
        dependencies: list[object] = [d.call for d in route.dependant.dependencies]
        assert require_account in dependencies, f"{route.path} 가 로그인을 요구하지 않는다"
