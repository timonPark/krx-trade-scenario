import logging
import time

import pytest

from krx_trade_scenario.outbound import Unreachable, call, keep_gap
from tests.fake_server import closed_port_url
from tests.fake_toss import FAKE_PUBLIC_IP, FakeToss

SECRET_PATH: str = "/bot123456:secret-in-the-path/sendMessage"


def test_call_returns_the_response_whatever_the_status(fake_toss: FakeToss) -> None:
    assert call("GET", f"{fake_toss.base_url}/ip").text == FAKE_PUBLIC_IP
    assert call("GET", f"{fake_toss.base_url}/no-such-path").status_code == 404


def test_unreachable_carries_no_original_exception() -> None:
    with pytest.raises(Unreachable) as raised:
        call("POST", f"{closed_port_url()}{SECRET_PATH}", json={"text": "hi"})

    assert raised.value.__cause__ is None
    assert raised.value.__context__ is None
    assert "secret-in-the-path" not in str(raised.value)


def test_requests_are_not_logged(fake_toss: FakeToss, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)

    call("GET", f"{fake_toss.base_url}{SECRET_PATH}")

    assert "secret-in-the-path" not in caplog.text


def test_invalid_url_is_unreachable_without_the_url() -> None:
    # 제어 문자가 든 주소는 httpx.InvalidURL 이 된다 (HTTPError 의 하위가 아니다).
    with pytest.raises(Unreachable) as raised:
        call("GET", "http://bad\x00host/bot123456:secret-in-the-path")

    assert raised.value.__context__ is None
    assert "secret-in-the-path" not in str(raised.value)


def test_calls_to_a_paced_address_keep_the_gap(fake_toss: FakeToss) -> None:
    keep_gap(fake_toss.base_url, 0.2)
    started: float = time.monotonic()

    call("GET", f"{fake_toss.base_url}/ip")
    call("GET", f"{fake_toss.base_url}/ip")
    call("GET", f"{fake_toss.base_url}/ip")

    assert time.monotonic() - started >= 0.4


def test_other_addresses_are_not_paced(fake_toss: FakeToss) -> None:
    keep_gap("http://127.0.0.1:1", 5.0)
    started: float = time.monotonic()

    call("GET", f"{fake_toss.base_url}/ip")
    call("GET", f"{fake_toss.base_url}/ip")

    assert time.monotonic() - started < 1.0
