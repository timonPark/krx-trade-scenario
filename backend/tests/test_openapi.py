import json
from typing import Any

import pytest

from krx_trade_scenario.cli import main
from tests.conftest import UseSettings


def openapi_command_output(capsys: pytest.CaptureFixture[str]) -> dict[str, Any]:
    main(["openapi"])
    return json.loads(capsys.readouterr().out)


def test_openapi_command_lists_health_path(capsys: pytest.CaptureFixture[str]) -> None:
    document: dict[str, Any] = openapi_command_output(capsys)

    assert "/api/health" in document["paths"]


def test_openapi_command_describes_health_fields(capsys: pytest.CaptureFixture[str]) -> None:
    document: dict[str, Any] = openapi_command_output(capsys)

    properties: dict[str, Any] = document["components"]["schemas"]["Health"]["properties"]
    assert properties["status"]["type"] == "string"
    assert properties["dry_run"]["type"] == "boolean"


def test_openapi_command_works_without_database(
    capsys: pytest.CaptureFixture[str], use_settings: UseSettings
) -> None:
    use_settings(KRX_DATABASE_URL="postgresql+psycopg://nobody@127.0.0.1:1/unreachable")

    document: dict[str, Any] = openapi_command_output(capsys)

    assert document["info"]["title"] == "krx-trade-scenario"
