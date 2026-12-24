import hashlib
import os
from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Protocol

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.models import AccountRow
from krx_trade_scenario.accounts.passwords import hash_password
from krx_trade_scenario.accounts.session_toss import forget_all_session_toss
from krx_trade_scenario.api.app import create_app
from krx_trade_scenario.broker.toss import forget_toss_tokens
from krx_trade_scenario.collect.dart import forget_corp_codes
from krx_trade_scenario.collect.themes import forget_themes
from krx_trade_scenario.config import REAL_SERVICE_URLS, REPO_ROOT, Settings, get_settings
from krx_trade_scenario.db import get_engine, open_db_session
from krx_trade_scenario.outbound import forget_gaps
from krx_trade_scenario.writability.background import get_judging_queue
from tests.fake_dart import FAKE_DART_KEY, FakeDart
from tests.fake_naver import FakeNaver
from tests.fake_server import FakeServer, closed_port_url, start_fake_server
from tests.fake_telegram import (
    ANOTHER_BOT_TOKEN,
    ANOTHER_CHAT_ID,
    FAKE_BOT_TOKEN,
    FAKE_CHAT_ID,
    FakeTelegram,
)
from tests.fake_toss import (
    FAKE_ACCESS_TOKEN,
    FAKE_CLIENT_ID,
    FAKE_CLIENT_SECRET,
    FIRST_ACCOUNT_NO,
    PUBLIC_IP_PATH,
    SECOND_ACCOUNT_NO,
    FakeToss,
)

TEST_DATABASE_BASE: str = "krx_trade_scenario_test"


def database_name_for(repo_root: Path, worker: str = "") -> str:
    """테스트 DB 이름. 작업 폴더마다 달라 동시에 돌려도 서로 기다리지 않는다 (#156).

    본 작업 폴더(.git 이 폴더)는 기본 이름이고, git worktree 로 만든 작업 폴더(.git 이 파일)는
    루트 경로의 sha256 앞 8자를 붙인다. 나눠 돌면 워커 이름(gw0 등)도 붙인다 (#231).
    """
    suffix: str = f"_{worker}" if worker else ""
    if (repo_root / ".git").is_dir():
        return f"{TEST_DATABASE_BASE}{suffix}"
    digest: str = hashlib.sha256(str(repo_root.resolve()).encode()).hexdigest()[:8]
    return f"{TEST_DATABASE_BASE}_{digest}{suffix}"


# pytest-xdist 가 워커마다 넣는 환경변수. 나누지 않고 돌리면 없다.
XDIST_WORKER: str = os.environ.get("PYTEST_XDIST_WORKER", "")
TEST_DATABASE: str = database_name_for(REPO_ROOT, XDIST_WORKER)
TEST_SESSION_SECRET: str = "test-only-session-secret-0123456789abcdef"
TEST_PASSWORD: str = "테스트-비밀번호-1234"
TEST_TELEGRAM_KEY: str = "test-only-telegram-key-0123456789abcdef"
WRONG_PASSWORD: str = "틀린-비밀번호-0000"
# 다른 계정으로 접근하는 테스트의 두 번째 계정과 그 계정의 토스 키.
MINA_PASSWORD: str = "미나-비밀번호-5678"
MINA_CLIENT_ID: str = "tsck_live_mina-client-id-for-tests"
MINA_SECRET: str = "mina-client-secret-0123"
# 응답과 로그 어디에도 나오면 안 되는 값: 가짜 서버들의 키·토큰, 가리지 않은 계좌번호, 비밀번호.
SECRETS: tuple[str, ...] = (
    FAKE_CLIENT_ID,
    FAKE_CLIENT_SECRET,
    FAKE_ACCESS_TOKEN,
    FIRST_ACCOUNT_NO,
    SECOND_ACCOUNT_NO,
    MINA_CLIENT_ID,
    MINA_SECRET,
    FAKE_BOT_TOKEN,
    FAKE_CHAT_ID,
    ANOTHER_BOT_TOKEN,
    ANOTHER_CHAT_ID,
    FAKE_DART_KEY,
    TEST_PASSWORD,
    WRONG_PASSWORD,
    MINA_PASSWORD,
    TEST_SESSION_SECRET,
    TEST_TELEGRAM_KEY,
)


class UseSettings(Protocol):
    """use_settings fixture 의 모양: 환경변수 이름과 값(글자)을 받는다."""

    def __call__(self, **env: str) -> None: ...


def build_test_database_url() -> str:
    """개발용 저장소와 같은 서버의, 테스트 전용 데이터베이스 주소. 주소 뒤의 매개변수는 버린다."""
    url = make_url(Settings(_env_file=None).database_url)
    return url.set(database=TEST_DATABASE, query={}).render_as_string(hide_password=False)


def clear_cached_settings() -> None:
    """뒤에서 도는 판정이 저장소 연결을 쓰므로, 끝난 뒤에 연결을 닫는다."""
    if get_judging_queue.cache_info().currsize:
        get_judging_queue().wait_until_empty()
    get_judging_queue.cache_clear()
    if get_engine.cache_info().currsize:
        get_engine().dispose()
    get_settings.cache_clear()
    get_engine.cache_clear()


@pytest.fixture(autouse=True)
def isolate_settings(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """모든 테스트는 저장소 루트의 .env 를 읽지 않는다.

    저장소는 늘 테스트 전용 데이터베이스를 가리킨다.
    """
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    monkeypatch.setenv("KRX_SESSION_SECRET", TEST_SESSION_SECRET)
    monkeypatch.setenv("KRX_TELEGRAM_KEY", TEST_TELEGRAM_KEY)
    monkeypatch.setenv("KRX_DATABASE_URL", build_test_database_url())
    # 가짜 서버를 띄우지 않은 테스트가 실제 바깥 서비스에 닿지 않게 한다.
    # 서비스 목록은 설정(REAL_SERVICE_URLS)에만 있다.
    for field in REAL_SERVICE_URLS:
        monkeypatch.setenv(f"KRX_{field.upper()}", closed_port_url())
    monkeypatch.delenv("KRX_DART_KEY", raising=False)
    clear_cached_settings()
    yield
    clear_cached_settings()


@pytest.fixture(autouse=True)
def empty_memory_keys() -> Iterator[None]:
    """세션의 토스 키와 토스 토큰은 프로세스 메모리에 있다. 테스트마다 빈 채로 시작하고 끝낸다."""
    forget_all_session_toss()
    forget_toss_tokens()
    forget_gaps()
    yield
    forget_gaps()
    forget_all_session_toss()
    forget_toss_tokens()


def create_test_database_if_missing(url: str) -> None:
    admin: Engine = create_engine(
        make_url(url).set(database="postgres"), isolation_level="AUTOCOMMIT"
    )
    with admin.connect() as connection:
        exists: object = connection.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": TEST_DATABASE}
        ).scalar()
        if not exists:
            connection.execute(text(f'CREATE DATABASE "{TEST_DATABASE}"'))
    admin.dispose()


def drop_test_database(url: str) -> None:
    admin: Engine = create_engine(
        make_url(url).set(database="postgres"), isolation_level="AUTOCOMMIT"
    )
    with admin.connect() as connection:
        connection.execute(text(f'DROP DATABASE IF EXISTS "{TEST_DATABASE}" WITH (FORCE)'))
    admin.dispose()


@pytest.fixture(scope="session")
def migrated_test_database() -> Iterator[None]:
    """최신 마이그레이션의 테스트 DB. 워커의 것은 쌓이지 않게 끝나면 지운다."""
    url: str = build_test_database_url()
    create_test_database_if_missing(url)
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("KRX_DATABASE_URL", url)
        get_settings.cache_clear()
        command.upgrade(Config(str(REPO_ROOT / "backend" / "alembic.ini")), "head")
    get_settings.cache_clear()
    yield
    if XDIST_WORKER:
        drop_test_database(url)


def empty_test_tables(session: Session) -> None:
    """지금 붙은 데이터베이스가 테스트 전용인지 확인한 뒤에만 표를 비운다."""
    connected: object = session.execute(text("SELECT current_database()")).scalar()
    assert connected == TEST_DATABASE, f"테스트가 {connected} 에 붙었다. 비우지 않는다."
    session.execute(text("TRUNCATE accounts, sessions, account_secrets RESTART IDENTITY CASCADE"))
    session.commit()


@pytest.fixture
def db(migrated_test_database: None) -> Iterator[Session]:
    """비워 둔 테스트 전용 데이터베이스. 앱도 이 데이터베이스를 쓴다."""
    with open_db_session() as session:
        empty_test_tables(session)
        yield session


@pytest.fixture
def make_account(db: Session) -> Callable[..., AccountRow]:
    """계정을 저장소에 바로 만든다. 비밀번호를 주지 않으면 TEST_PASSWORD."""

    def create(
        login_id: str, role: str = "user", suspended: bool = False, password: str = TEST_PASSWORD
    ) -> AccountRow:
        row: AccountRow = AccountRow(
            login_id=login_id, password_hash=hash_password(password), role=role, suspended=suspended
        )
        db.add(row)
        db.commit()
        return row

    return create


def new_client() -> TestClient:
    """같은 네트워크(127.0.0.1)에서 보내는 요청 도구. 쿠키를 따로 갖는다."""
    return TestClient(create_app(), client=("127.0.0.1", 50000))


@pytest.fixture
def client(db: Session) -> TestClient:
    return new_client()


def log_in(client: TestClient, login_id: str = "jiho", password: str = TEST_PASSWORD) -> Response:
    """그 요청 도구로 로그인을 보낸다. 결과는 확인하지 않는다."""
    return client.post("/api/auth/login", json={"login_id": login_id, "password": password})


def log_in_again(login_id: str = "jiho", password: str = TEST_PASSWORD) -> TestClient:
    """이미 있는 계정으로 새로 로그인한 요청 도구. 쿠키가 따로인 새 도구다."""
    client: TestClient = new_client()
    assert log_in(client, login_id, password).status_code == 200
    return client


def assert_no_secrets(texts: list[str], log_text: str, extra: tuple[str, ...] = ()) -> None:
    """응답들과 로그 어디에도 SECRETS 와 그 테스트가 덧붙인 값이 없다."""
    for shown in [*texts, log_text]:
        for secret in SECRETS + extra:
            assert secret not in shown


@pytest.fixture
def logged_in(db: Session, make_account: Callable[..., AccountRow]) -> Callable[..., TestClient]:
    """계정을 만들고 로그인한 요청 도구를 돌려준다. 부를 때마다 쿠키가 따로인 새 도구다."""

    def create_and_log_in(
        login_id: str = "jiho", role: str = "user", password: str = TEST_PASSWORD
    ) -> TestClient:
        make_account(login_id, role=role, password=password)
        return log_in_again(login_id, password)

    return create_and_log_in


@pytest.fixture
def use_settings(monkeypatch: pytest.MonkeyPatch) -> UseSettings:
    """환경변수를 넣고 설정 캐시와 저장소 연결 캐시를 함께 비운다. 테스트가 끝나면 되돌린다.

    예: use_settings(KRX_HOST="127.0.0.1", KRX_DRY_RUN="false")
    """

    def apply(**env: str) -> None:
        for name, value in env.items():
            monkeypatch.setenv(name, value)
        clear_cached_settings()

    return apply


@pytest.fixture
def fake_telegram(use_settings: UseSettings) -> Iterator[FakeTelegram]:
    """가짜 텔레그램 서버를 띄우고 앱이 그곳을 부르게 한다."""
    fake: FakeTelegram = FakeTelegram()
    server: FakeServer = start_fake_server(fake.reply)
    fake.base_url = server.base_url
    use_settings(KRX_TELEGRAM_BASE_URL=server.base_url)
    yield fake
    server.close()


@pytest.fixture
def fake_toss(use_settings: UseSettings) -> Iterator[FakeToss]:
    """가짜 토스 서버를 띄우고 앱이 그곳을 부르게 한다. 같은 서버가 공인 IP 서비스도 흉내 낸다."""
    fake: FakeToss = FakeToss()
    server: FakeServer = start_fake_server(fake.reply)
    fake.base_url = server.base_url
    use_settings(
        KRX_TOSS_BASE_URL=server.base_url, KRX_PUBLIC_IP_URL=f"{server.base_url}{PUBLIC_IP_PATH}"
    )
    yield fake
    server.close()


@pytest.fixture(autouse=True)
def empty_corp_codes() -> Iterator[None]:
    """DART 고유번호 목록은 프로세스 메모리에 하루 동안 있다. 테스트마다 새로 받게 한다."""
    forget_corp_codes()
    forget_themes()
    yield
    forget_corp_codes()
    forget_themes()


@pytest.fixture
def fake_dart(use_settings: UseSettings) -> Iterator[FakeDart]:
    """가짜 DART 서버를 띄우고 앱이 가짜 키로 그곳을 부르게 한다."""
    fake: FakeDart = FakeDart()
    server: FakeServer = start_fake_server(fake.reply)
    fake.base_url = server.base_url
    use_settings(KRX_DART_BASE_URL=server.base_url, KRX_DART_KEY=FAKE_DART_KEY)
    yield fake
    server.close()


@pytest.fixture
def fake_naver(use_settings: UseSettings) -> Iterator[FakeNaver]:
    """가짜 네이버 증권 서버를 띄우고 앱이 그곳을 부르게 한다."""
    fake: FakeNaver = FakeNaver()
    server: FakeServer = start_fake_server(fake.reply)
    fake.base_url = server.base_url
    use_settings(KRX_NAVER_BASE_URL=server.base_url)
    yield fake
    server.close()


def find_account(db: Session, login_id: str) -> AccountRow:
    """저장소의 최신 값을 읽는다 (expire_all).

    커밋하지 않은 변경이 있으면 버려지므로 커밋한 뒤에 부른다.
    """
    db.expire_all()
    return db.scalars(select(AccountRow).where(AccountRow.login_id == login_id)).one()


def lock_account(db: Session, login_id: str) -> None:
    """그 계정을 지금부터 10분 동안 잠근다."""
    find_account(db, login_id).locked_until = datetime.now(UTC) + timedelta(minutes=10)
    db.commit()


def save_toss_key(
    client: TestClient,
    account_ref: str = "1",
    password: str = TEST_PASSWORD,
    secret: str = FAKE_CLIENT_SECRET,
    client_id: str = FAKE_CLIENT_ID,
) -> Response:
    """토스 키를 저장하는 요청. 키를 주지 않으면 가짜 토스의 키."""
    body: dict[str, str] = {
        "client_id": client_id,
        "client_secret": secret,
        "password": password,
        "account_ref": account_ref,
    }
    return client.put("/api/connection/toss", json=body)


@pytest.fixture
def toss_connected(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss
) -> Callable[..., TestClient]:
    """계정을 만들고 로그인해 토스 키까지 저장한 요청 도구를 돌려준다.

    키를 주면 가짜 토스가 그 키를 받아 주게 등록한 뒤 저장한다.
    """

    def connect(
        login_id: str = "jiho",
        password: str = TEST_PASSWORD,
        client_id: str = FAKE_CLIENT_ID,
        secret: str = FAKE_CLIENT_SECRET,
        account_ref: str = "1",
    ) -> TestClient:
        fake_toss.valid_keys.add((client_id, secret))
        client: TestClient = logged_in(login_id, password=password)
        saved: Response = save_toss_key(client, account_ref, password, secret, client_id)
        assert saved.status_code == 200
        return client

    return connect
