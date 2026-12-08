"""명령줄 진입점: `uv run krx-trade-scenario serve`."""

import argparse

import uvicorn

from krx_trade_scenario.config import get_settings


def main() -> None:
    parser = argparse.ArgumentParser(prog="krx-trade-scenario")
    sub = parser.add_subparsers(dest="command", required=True)
    serve = sub.add_parser("serve", help="웹 서버를 띄운다")
    serve.add_argument("--reload", action="store_true", help="코드가 바뀌면 다시 시작한다 (개발용)")
    args = parser.parse_args()

    if args.command == "serve":
        settings = get_settings()
        uvicorn.run(
            "krx_trade_scenario.api.app:create_app",
            factory=True,
            host=settings.host,
            port=settings.port,
            reload=args.reload,
        )
