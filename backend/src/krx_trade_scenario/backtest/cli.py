"""과거 자료 검증의 명령줄: `uv run krx-backtest collect`, `uv run krx-backtest report`.

collect: 아이디와 비밀번호를 물어 그 계정의 토스 키를 풀고(메모리에만 둔다), 5년치 과거 자료를 캐시
폴더에 모은다. 저장소(docker compose)가 켜져 있어야 하고, DART 키는 .env 의 KRX_DART_KEY 를 쓴다.
report: 모은 자료로 전 종목을 하루씩 다시 돌려 판정 보고서(report.html)를 쓴다. 키가 필요 없다.
"""

import argparse
import getpass
import sys
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime
from pathlib import Path

from sqlalchemy.exc import OperationalError

from krx_trade_scenario.accounts.service import Account, AccountLocked, authenticate
from krx_trade_scenario.accounts.toss_key import TossKey, TossKeyMissing, unlock_toss_key
from krx_trade_scenario.backtest import store
from krx_trade_scenario.backtest.collect import CollectAborted, Summary, collect_history
from krx_trade_scenario.backtest.replay import (
    ReplaySettings,
    StockHistory,
    Trade,
    eligible_flags,
    load_history,
    replay_stock,
    screen_stock,
)
from krx_trade_scenario.backtest.report import (
    Periods,
    Runner,
    Screening,
    Validation,
    count_screening,
    merged,
    periods_of,
    render_report,
    validate,
    verdict_text,
)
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
    report_parser: argparse.ArgumentParser = sub.add_parser(
        "report", help="모은 자료로 전 종목을 다시 돌려 판정 보고서(report.html)를 쓴다"
    )
    report_parser.add_argument(
        "--cache-dir", type=Path, default=DEFAULT_CACHE_DIR, help="모은 폴더"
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


BROKEN_DATA: tuple[type[Exception], ...] = (ValueError, KeyError, IndexError, TypeError)


def screen_job(job: tuple[Path, str, Periods]) -> tuple[list[bool], Screening] | None:
    """종목 하나의 날마다 사도 되는 종목 판정과, 앞 구간에서 센 것. 자료가 깨졌으면 None."""
    root, code, periods = job
    try:
        history: StockHistory = load_history(root, code)
        judged = screen_stock(history, periods.first_day)
    except BROKEN_DATA:
        return None
    front = [
        j
        for c, j in zip(history.candles, judged, strict=True)
        if j is not None and c.day < periods.split_day
    ]
    return eligible_flags(judged), count_screening(front)


def screen_all(
    root: Path, codes: list[str], periods: Periods, say: Callable[[str], None]
) -> tuple[dict[str, list[bool]], Screening]:
    """판정은 설정과 상관없어 종목마다 한 번만 하고, 설정마다의 다시 돌리기가 나눠 쓴다."""
    flags: dict[str, list[bool]] = {}
    total: Screening = Screening()
    with ProcessPoolExecutor() as pool:
        jobs: list[tuple[Path, str, Periods]] = [(root, c, periods) for c in codes]
        for code, found in zip(codes, pool.map(screen_job, jobs, chunksize=8), strict=True):
            if found is not None:
                flags[code], counted = found
                total = merged(total, counted)
    say(f"사도 되는 종목 판정: {len(flags)}/{len(codes)} 종목")
    return flags, total


def run_stock(job: tuple[Path, str, list[ReplaySettings], list[bool]]) -> list[list[Trade]] | None:
    """종목 하나를 설정마다 다시 돌린다. 프로세스마다 따로 돈다.

    자료가 깨져 돌리지 못하면 None 이다 (그 종목만 빼고 이어 간다).
    """
    root, code, batch, flags = job
    try:
        history: StockHistory = load_history(root, code)
        return [replay_stock(history, settings, flags) for settings in batch]
    except BROKEN_DATA:
        return None


def parallel_runner(root: Path, flags: dict[str, list[bool]], say: Callable[[str], None]) -> Runner:
    """설정 묶음을 받아 전 종목을 여러 프로세스로 돌리고 설정마다 거래를 모은다."""
    codes: list[str] = list(flags)

    def run(batch: list[ReplaySettings]) -> list[list[Trade]]:
        totals: list[list[Trade]] = [[] for _ in batch]
        jobs: list[tuple[Path, str, list[ReplaySettings], list[bool]]] = [
            (root, c, batch, flags[c]) for c in codes
        ]
        failed: list[str] = []
        with ProcessPoolExecutor() as pool:
            results = pool.map(run_stock, jobs, chunksize=8)
            for done, (code, per_stock) in enumerate(zip(codes, results, strict=True), start=1):
                failed += [code] if per_stock is None else []
                for index, trades in enumerate(per_stock or []):
                    totals[index] += trades
                if done % 100 == 0 or done == len(codes):
                    say(f"설정 {len(batch)}개: {done}/{len(codes)} 종목")
        if failed:
            say(f"자료가 깨져 돌리지 못한 종목 {len(failed)}개: {', '.join(failed)}")
        return totals

    return run


def report_periods(root: Path, codes: list[str]) -> Periods:
    """판정 첫날(period.json)부터 일봉 마지막 날까지."""
    period_file: Path = root / "period.json"
    if not codes or not period_file.is_file():
        raise CannotStart(
            "모은 자료가 없습니다. 먼저 uv run krx-backtest collect 를 실행해 주세요."
        )
    first_day: date = date.fromisoformat(store.read_json(period_file)["first_day"])
    last_day: date = max(candles[-1].day for c in codes if (candles := store.read_candles(root, c)))
    periods: Periods | str = periods_of(first_day, last_day)
    if isinstance(periods, str):
        raise CannotStart(periods)
    return periods


def report(cache_dir: Path) -> None:
    codes: list[str] = [
        s.code for s in store.read_stocks(cache_dir) if store.has_data(cache_dir, s.code, "candles")
    ]
    periods: Periods = report_periods(cache_dir, codes)
    flags, screening = screen_all(cache_dir, codes, periods, say_now)
    result: Validation = validate(parallel_runner(cache_dir, flags, say_now), periods)
    path: Path = cache_dir / "report.html"
    path.write_text(render_report(result, periods, screening), encoding="utf-8")
    say_now(f"판정: {verdict_text(result)}. 보고서: {path}")


def say_now(message: str) -> None:
    """오래 도는 명령이라 출력을 바로 내보낸다 (파일로 돌려도 진행이 보이게)."""
    print(message, flush=True)


def main(argv: list[str] | None = None) -> None:
    args: argparse.Namespace = build_parser().parse_args(argv)
    try:
        if args.command == "report":
            report(args.cache_dir)
            return
        collect(args.cache_dir)
    except (CannotStart, CollectAborted) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
