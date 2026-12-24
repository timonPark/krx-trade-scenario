"""명령줄 진입점: `uv run krx-trade-scenario <명령>`."""

import argparse
import errno
import getpass
import json
import socket
import sys
from ipaddress import ip_address
from pathlib import Path

import uvicorn
from sqlalchemy.exc import OperationalError

from krx_trade_scenario.accounts.service import Account, AccountInputError, create_account
from krx_trade_scenario.api.app import create_app
from krx_trade_scenario.config import (
    MIN_SESSION_SECRET_LENGTH,
    MIN_TELEGRAM_KEY_LENGTH,
    Settings,
    get_settings,
)
from krx_trade_scenario.db import open_db_session


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="krx-trade-scenario")
    sub = parser.add_subparsers(dest="command", required=True)
    serve = sub.add_parser("serve", help="웹 서버를 띄운다")
    serve.add_argument("--reload", action="store_true", help="코드가 바뀌면 다시 시작한다 (개발용)")
    sub.add_parser("openapi", help="OpenAPI 문서를 JSON 으로 출력한다 (서버를 띄우지 않는다)")
    sub.add_parser("create-admin", help="관리자 계정을 만든다 (아이디와 비밀번호를 묻는다)")
    return parser


def is_this_pc_only(host: str) -> bool:
    """듣는 주소가 이 PC 자신이라 네트워크의 다른 기기가 닿을 수 없는가."""
    if host == "localhost":
        return True
    try:
        return ip_address(host).is_loopback
    except ValueError:
        return False


def find_reason_not_to_serve(settings: Settings) -> str | None:
    """인증서와 듣는 주소를 보고, 서버를 띄우면 안 되는 사유를 돌려준다. 없으면 None."""
    cert: Path | None = settings.tls_cert_file
    key: Path | None = settings.tls_key_file
    if (cert is None) != (key is None):
        return "KRX_TLS_CERT_FILE 과 KRX_TLS_KEY_FILE 은 둘 다 설정해야 합니다."
    for path in (cert, key):
        if path is not None and not path.is_file():
            return f"인증서 파일이 없습니다: {path}"
    if not settings.tls_enabled and not is_this_pc_only(settings.host):
        return (
            f"{settings.host} 에서 들으려면 HTTPS 인증서가 필요합니다. "
            "KRX_TLS_CERT_FILE 과 KRX_TLS_KEY_FILE 을 설정하세요 (backend/README.md)."
        )
    return None


def find_session_secret_problem(settings: Settings) -> str | None:
    """세션 열쇠가 없거나 짧아 서버를 띄우면 안 되는 사유. 문제가 없으면 None."""
    if settings.usable_session_secret is None:
        return (
            f"KRX_SESSION_SECRET 을 {MIN_SESSION_SECRET_LENGTH}자 이상으로 설정하세요 "
            "(만드는 방법은 .env.example)."
        )
    return None


def find_telegram_key_problem(settings: Settings) -> str | None:
    """텔레그램 열쇠가 없거나 짧아 서버를 띄우면 안 되는 사유. 문제가 없으면 None."""
    if settings.usable_telegram_key is None:
        return (
            f"KRX_TELEGRAM_KEY 를 {MIN_TELEGRAM_KEY_LENGTH}자 이상으로 설정하세요 "
            "(만드는 방법은 .env.example)."
        )
    return None


def find_reason_not_to_start(settings: Settings) -> str | None:
    """서버를 띄우면 안 되는 첫 사유. 없으면 None."""
    return (
        find_session_secret_problem(settings)
        or find_telegram_key_problem(settings)
        or find_reason_not_to_serve(settings)
    )


def is_port_taken(host: str, port: int) -> bool:
    """다른 프로그램이 그 주소에서 듣고 있는가. 주소가 틀린 것은 여기서 가리지 않는다."""
    try:
        with socket.create_server((host, port)):
            return False
    except OSError as error:
        return error.errno == errno.EADDRINUSE


def find_port_problem(settings: Settings) -> str | None:
    """서버가 이미 떠 있으면 그 사유.

    uvicorn 은 포트를 열기 전에 끊긴 판정을 정리하므로, 먼저 막지 않으면 떠 있는 서버의 판정이
    작성 실패가 된다.
    """
    if is_port_taken(settings.host, settings.port):
        return (
            f"{settings.host}:{settings.port} 가 이미 쓰이고 있습니다. 떠 있는 서버를 먼저 끄세요."
        )
    return None


def serve(reload: bool) -> None:
    settings: Settings = get_settings()
    problem: str | None = find_reason_not_to_start(settings) or find_port_problem(settings)
    if problem is not None:
        print(problem, file=sys.stderr)
        sys.exit(1)
    uvicorn.run(
        "krx_trade_scenario.api.app:create_app",
        factory=True,
        host=settings.host,
        port=settings.port,
        reload=reload,
        # 보낸 주소는 연결의 상대 주소로만 판단한다. X-Forwarded-For 같은 머리말을 믿지 않는다.
        proxy_headers=False,
        ssl_certfile=str(settings.tls_cert_file) if settings.tls_enabled else None,
        ssl_keyfile=str(settings.tls_key_file) if settings.tls_enabled else None,
    )


def print_openapi() -> None:
    print(json.dumps(create_app().openapi(), ensure_ascii=False, indent=2, sort_keys=True))


def ask_new_password() -> str:
    first: str = getpass.getpass("비밀번호 (화면에 보이지 않음): ")
    second: str = getpass.getpass("비밀번호 한 번 더: ")
    if first != second:
        raise AccountInputError("두 비밀번호가 같지 않습니다.")
    return first


def create_admin() -> None:
    login_id: str = input("관리자 아이디: ")
    try:
        password: str = ask_new_password()
        with open_db_session() as db:
            account: Account = create_account(db, login_id, password, role="admin")
    except AccountInputError as error:
        print(error, file=sys.stderr)
        sys.exit(1)
    except OperationalError:
        print(
            "저장소에 연결하지 못했습니다. 저장소를 켜고(docker compose up -d) 다시 하세요.",
            file=sys.stderr,
        )
        sys.exit(1)
    print(f"관리자 계정을 만들었습니다: {account.login_id}")


def main(argv: list[str] | None = None) -> None:
    args: argparse.Namespace = build_parser().parse_args(argv)
    if args.command == "serve":
        serve(args.reload)
    elif args.command == "openapi":
        print_openapi()
    elif args.command == "create-admin":
        create_admin()
