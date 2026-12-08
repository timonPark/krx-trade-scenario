"""명령줄 진입점: `uv run krx-trade-scenario <명령>`."""

import argparse
import json

import uvicorn

from krx_trade_scenario.api.app import create_app
from krx_trade_scenario.config import Settings, get_settings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="krx-trade-scenario")
    sub = parser.add_subparsers(dest="command", required=True)
    serve = sub.add_parser("serve", help="웹 서버를 띄운다")
    serve.add_argument("--reload", action="store_true", help="코드가 바뀌면 다시 시작한다 (개발용)")
    sub.add_parser("openapi", help="OpenAPI 문서를 JSON 으로 출력한다 (서버를 띄우지 않는다)")
    return parser


def serve(reload: bool) -> None:
    settings: Settings = get_settings()
    uvicorn.run(
        "krx_trade_scenario.api.app:create_app",
        factory=True,
        host=settings.host,
        port=settings.port,
        reload=reload,
    )


def print_openapi() -> None:
    print(json.dumps(create_app().openapi(), ensure_ascii=False, indent=2, sort_keys=True))


def main(argv: list[str] | None = None) -> None:
    args: argparse.Namespace = build_parser().parse_args(argv)
    if args.command == "serve":
        serve(args.reload)
    elif args.command == "openapi":
        print_openapi()
