from collections.abc import Iterator

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from krx_trade_scenario import cli
from krx_trade_scenario.accounts.models import AccountRow
from krx_trade_scenario.config import get_settings
from krx_trade_scenario.db import get_engine


def answer_prompts(monkeypatch: pytest.MonkeyPatch, login_id: str, *passwords: str) -> None:
    """create-admin 이 묻는 아이디와 비밀번호 두 번에 차례로 답한다."""
    monkeypatch.setattr("builtins.input", lambda prompt="": login_id)
    answers: Iterator[str] = iter(passwords)
    monkeypatch.setattr(cli.getpass, "getpass", lambda prompt="": next(answers))


def count_accounts(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(AccountRow)) or 0


def test_create_admin_stores_admin_with_argon2id_hash(
    db: Session, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    answer_prompts(monkeypatch, "admin", "관리자-비밀번호-1", "관리자-비밀번호-1")

    cli.main(["create-admin"])

    row: AccountRow = db.scalars(select(AccountRow)).one()
    assert (row.login_id, row.role, row.suspended) == ("admin", "admin", False)
    assert row.password_hash.startswith("$argon2id$")
    assert "관리자-비밀번호-1" not in row.password_hash
    assert "admin" in capsys.readouterr().out


def refuse_create_admin(capsys: pytest.CaptureFixture[str]) -> str:
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["create-admin"])
    assert exit_info.value.code == 1
    return capsys.readouterr().err


def test_create_admin_refuses_existing_login_id(
    db: Session, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    answer_prompts(monkeypatch, "admin", "관리자-비밀번호-1", "관리자-비밀번호-1")
    cli.main(["create-admin"])
    answer_prompts(monkeypatch, "admin", "다른-비밀번호-22", "다른-비밀번호-22")

    assert "이미 있습니다" in refuse_create_admin(capsys)
    assert count_accounts(db) == 1


@pytest.mark.parametrize(
    "login_id, first, second, reason",
    [
        ("admin", "short7!", "short7!", "8자"),
        ("admin", "관리자-비밀번호-1", "관리자-비밀번호-2", "같지 않습니다"),
        ("   ", "관리자-비밀번호-1", "관리자-비밀번호-1", "아이디"),
    ],
)
def test_create_admin_refuses_bad_input(
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    login_id: str,
    first: str,
    second: str,
    reason: str,
) -> None:
    answer_prompts(monkeypatch, login_id, first, second)

    assert reason in refuse_create_admin(capsys)
    assert count_accounts(db) == 0


def test_create_admin_refuses_too_long_login_id(
    db: Session, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    answer_prompts(monkeypatch, "a" * 65, "관리자-비밀번호-1", "관리자-비밀번호-1")

    assert "64자" in refuse_create_admin(capsys)
    assert count_accounts(db) == 0


def test_create_admin_explains_when_database_is_down(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("KRX_DATABASE_URL", "postgresql+psycopg://nobody@127.0.0.1:1/unreachable")
    get_settings.cache_clear()
    get_engine.cache_clear()
    answer_prompts(monkeypatch, "admin", "관리자-비밀번호-1", "관리자-비밀번호-1")

    assert "저장소에 연결하지 못했습니다" in refuse_create_admin(capsys)
