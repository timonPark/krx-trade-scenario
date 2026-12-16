"""과거 자료 검증의 명령줄: `uv run krx-backtest collect`.

아이디와 비밀번호를 물어 그 계정의 토스 키를 풀고(메모리에만 둔다), 5년치 과거 자료를 캐시 폴더에
모은다. 저장소(docker compose)가 켜져 있어야 하고, DART 키는 .env 의 KRX_DART_KEY 를 쓴다.
"""

import argparse
import getpass
import sys
from datetime import datetime
from pathlib import Path

from sqlalchemy.exc import OperationalError

from krx_trade_scenario.accounts.service import Account, AccountLocked, authenticate
from krx_trade_scenario.accounts.toss_key import TossKey, TossKeyMissing, unlock_toss_key
from krx_trade_scenario.backtest.collect import CollectAborted, Summary, collect_history
from krx_trade_scenario.backtest.store import DEFAULT_CACHE_DIR
from krx_trade_scenario.collect.indicators import KST
from krx_trade_scenario.db import open_db_session


class CannotStart(Exception):
    """명령을 시작할 수 없다. 메시지를 그대로 보여 준다."""


def build_parser() -> argparse.ArgumentParser:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(prog="krx-backtest")
    sub: argparse._SubParsersAction[argparse.ArgumentParser] = parser.add_subparsers(
        dest="command", required=True
    )
    collect_parser: argparse.ArgumentParser = sub.add_parser(
        "collect", help="5년치 과거 자료를 모은다 (끊기면 다시 실행해 잇는다)"
    )
    collect_parser.add_argument(
        "--cache-dir", type=Path, default=DEFAULT_CACHE_DIR, help="모을 폴더"
    )
    return parser


def log_in(login_id: str, password: str) -> Account:
    try:
        with open_db_session() as db:
            account: Account | None = authenticate(db, login_id, password)
    except OperationalError:
        raise CannotStart(
            "저장소에 연결하지 못했습니다. docker compose up -d 로 켜 주세요."
        ) from None
    except AccountLocked as error:
        raise CannotStart(
            f"잠긴 계정입니다. {error.retry_after_seconds}초 뒤에 다시 해 주세요."
        ) from None
    if account is None:
        raise CannotStart("아이디나 비밀번호가 맞지 않습니다.")
    return account


def ask_toss_key() -> TossKey:
    """아이디와 비밀번호를 물어 토스 키를 푼다."""
    login_id: str = input("아이디: ")
    password: str = getpass.getpass("비밀번호 (화면에 보이지 않음): ")
    account: Account = log_in(login_id, password)
    try:
        return unlock_toss_key(account, password).key
    except TossKeyMissing:
        raise CannotStart(
            "이 계정에 넣은 토스 키가 없습니다. 화면의 연결 설정에서 넣어 주세요."
        ) from None


def collect(cache_dir: Path) -> None:
    key: TossKey = ask_toss_key()
    summary: Summary = collect_history(key, datetime.now(KST), cache_dir, print)
    print(f"끝: 고른 종목 {summary.stocks}개, 받지 못한 것 {summary.failures}건 ({cache_dir})")
    if summary.failures:
        print("받지 못한 것은 failures.json 에 있습니다. 다시 실행하면 그것만 다시 받습니다.")


def main(argv: list[str] | None = None) -> None:
    args: argparse.Namespace = build_parser().parse_args(argv)
    try:
        collect(args.cache_dir)
    except (CannotStart, CollectAborted) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
