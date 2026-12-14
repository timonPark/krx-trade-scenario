from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta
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
from krx_trade_scenario.config import REPO_ROOT, Settings, get_settings
from krx_trade_scenario.db import get_engine, open_db_session
from tests.fake_dart import FAKE_DART_KEY, FakeDart
from tests.fake_naver import FakeNaver
from tests.fake_server import FakeServer, closed_port_url, start_fake_server
from tests.fake_telegram import FakeTelegram
from tests.fake_toss import FAKE_CLIENT_ID, FAKE_CLIENT_SECRET, PUBLIC_IP_PATH, FakeToss

TEST_DATABASE: str = "krx_trade_scenario_test"
TEST_SESSION_SECRET: str = "test-only-session-secret-0123456789abcdef"
TEST_PASSWORD: str = "테스트-비밀번호-1234"
TEST_TELEGRAM_KEY: str = "test-only-telegram-key-0123456789abcdef"
WRONG_PASSWORD: str = "틀린-비밀번호-0000"


class UseSettings(Protocol):
    """use_settings fixture 의 모양: 환경변수 이름과 값(글자)을 받는다."""

    def __call__(self, **env: str) -> None: ...


def build_test_database_url() -> str:
    """개발용 저장소와 같은 서버의, 테스트 전용 데이터베이스 주소. 주소 뒤의 매개변수는 버린다."""
    url = make_url(Settings(_env_file=None).database_url)
    return url.set(database=TEST_DATABASE, query={}).render_as_string(hide_password=False)


def clear_cached_settings() -> None:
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
    # 가짜 서버를 띄우지 않은 테스트가 실제 바깥 서비스(텔레그램, 토스, 공인 IP, DART, 네이버)에
    # 닿지 않게 한다.
    monkeypatch.setenv("KRX_TELEGRAM_BASE_URL", closed_port_url())
    monkeypatch.setenv("KRX_TOSS_BASE_URL", closed_port_url())
    monkeypatch.setenv("KRX_PUBLIC_IP_URL", closed_port_url())
    monkeypatch.setenv("KRX_DART_BASE_URL", closed_port_url())
    monkeypatch.setenv("KRX_NAVER_BASE_URL", closed_port_url())
    monkeypatch.delenv("KRX_DART_KEY", raising=False)
    clear_cached_settings()
    yield
    clear_cached_settings()


@pytest.fixture(autouse=True)
def empty_memory_keys() -> Iterator[None]:
    """세션의 토스 키와 토스 토큰은 프로세스 메모리에 있다. 테스트마다 빈 채로 시작하고 끝낸다."""
    forget_all_session_toss()
    forget_toss_tokens()
    yield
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


@pytest.fixture(scope="session")
def migrated_test_database() -> None:
    url: str = build_test_database_url()
    create_test_database_if_missing(url)
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("KRX_DATABASE_URL", url)
        get_settings.cache_clear()
        command.upgrade(Config(str(REPO_ROOT / "backend" / "alembic.ini")), "head")
    get_settings.cache_clear()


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


@pytest.fixture
def logged_in(db: Session, make_account: Callable[..., AccountRow]) -> Callable[..., TestClient]:
    """계정을 만들고 로그인한 요청 도구를 돌려준다. 부를 때마다 쿠키가 따로인 새 도구다."""

    def log_in(
        login_id: str = "jiho", role: str = "user", password: str = TEST_PASSWORD
    ) -> TestClient:
        make_account(login_id, role=role, password=password)
        client: TestClient = new_client()
        response: Response = client.post(
            "/api/auth/login", json={"login_id": login_id, "password": password}
        )
        assert response.status_code == 200
        return client

    return log_in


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
    yield
    forget_corp_codes()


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
) -> Response:
    """가짜 토스의 키로 토스 키를 저장하는 요청."""
    body: dict[str, str] = {
        "client_id": FAKE_CLIENT_ID,
        "client_secret": secret,
        "password": password,
        "account_ref": account_ref,
    }
    return client.put("/api/connection/toss", json=body)


@pytest.fixture
def toss_connected(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss
) -> Callable[..., TestClient]:
    """계정을 만들고 로그인해 토스 키까지 저장한 요청 도구를 돌려준다."""

    def connect(login_id: str = "jiho", password: str = TEST_PASSWORD) -> TestClient:
        client: TestClient = logged_in(login_id, password=password)
        assert save_toss_key(client, password=password).status_code == 200
        return client

    return connect


# 토스가 아닌 항목: DART 의 재무·공시와 네이버의 수급.
OTHER_ITEMS: tuple[str, ...] = ("financials", "disclosures", "flows")


def toss_missing(data: dict[str, object]) -> list[object]:
    """종목 자료의 missing 가운데 토스 항목만.

    토스만 보는 테스트는 DART 키가 없거나 네이버에 닿지 못해 생기는 줄을 뺀다.
    """
    items: list[dict[str, str]] = data["missing"]  # type: ignore[assignment]
    return [item for item in items if not item["item"].startswith(OTHER_ITEMS)]
