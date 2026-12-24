import socket
from pathlib import Path
from typing import Any

import pytest

from krx_trade_scenario import cli
from krx_trade_scenario.config import get_settings
from tests.conftest import UseSettings


@pytest.fixture
def started(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """uvicorn 을 실제로 띄우지 않고, 넘긴 값만 모은다."""
    captured: dict[str, Any] = {}

    def record_uvicorn_run(*args: Any, **kwargs: Any) -> None:
        captured.update(kwargs)

    monkeypatch.setattr(cli.uvicorn, "run", record_uvicorn_run)
    # 개발 서버가 떠 있어도 테스트가 통과하게 한다.
    monkeypatch.setattr(cli, "is_port_taken", lambda host, port: False, raising=False)
    return captured


@pytest.fixture(autouse=True)
def clear_listen_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("KRX_HOST", "KRX_TLS_CERT_FILE", "KRX_TLS_KEY_FILE"):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def cert_files(tmp_path: Path) -> tuple[Path, Path]:
    cert: Path = tmp_path / "cert.pem"
    key: Path = tmp_path / "key.pem"
    cert.write_text("가짜 인증서")
    key.write_text("가짜 열쇠")
    return cert, key


def refuse_to_serve(capsys: pytest.CaptureFixture[str], started: dict[str, Any]) -> str:
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["serve"])
    assert exit_info.value.code == 1
    assert started == {}
    message: str = capsys.readouterr().err.strip()
    assert len(message.splitlines()) == 1
    return message


@pytest.mark.parametrize("host", ["127.0.0.1", "localhost", "::1"])
def test_this_pc_only_without_certificate_serves_http(
    started: dict[str, Any], host: str, use_settings: UseSettings
) -> None:
    use_settings(KRX_HOST=host)

    cli.main(["serve"])

    assert started["host"] == host
    assert started["ssl_certfile"] is None
    assert get_settings().tls_enabled is False


@pytest.mark.parametrize("host", ["10.1.203.224", "127.0.0.1"])
def test_certificate_pair_serves_https(
    started: dict[str, Any],
    cert_files: tuple[Path, Path],
    host: str,
    use_settings: UseSettings,
) -> None:
    cert: Path = cert_files[0]
    key: Path = cert_files[1]
    use_settings(KRX_HOST=host, KRX_TLS_CERT_FILE=str(cert), KRX_TLS_KEY_FILE=str(key))

    cli.main(["serve"])

    assert started["ssl_certfile"] == str(cert)
    assert started["ssl_keyfile"] == str(key)
    assert get_settings().tls_enabled is True


def test_forwarded_headers_are_not_trusted(
    started: dict[str, Any], use_settings: UseSettings
) -> None:
    use_settings(KRX_HOST="127.0.0.1")

    cli.main(["serve"])

    assert started["proxy_headers"] is False


@pytest.mark.parametrize("host", ["10.1.203.224", "0.0.0.0", "::"])
def test_network_address_without_certificate_refuses(
    capsys: pytest.CaptureFixture[str],
    started: dict[str, Any],
    host: str,
    use_settings: UseSettings,
) -> None:
    use_settings(KRX_HOST=host)

    assert "인증서" in refuse_to_serve(capsys, started)


@pytest.mark.parametrize(
    "given, missing",
    [("KRX_TLS_CERT_FILE", "KRX_TLS_KEY_FILE"), ("KRX_TLS_KEY_FILE", "KRX_TLS_CERT_FILE")],
)
def test_only_one_certificate_setting_refuses(
    capsys: pytest.CaptureFixture[str],
    started: dict[str, Any],
    cert_files: tuple[Path, Path],
    given: str,
    missing: str,
    use_settings: UseSettings,
) -> None:
    use_settings(KRX_HOST="127.0.0.1", **{given: str(cert_files[0])})

    assert missing in refuse_to_serve(capsys, started)


@pytest.mark.parametrize("which", ["cert", "key", "directory"])
def test_certificate_path_that_is_not_a_file_refuses(
    capsys: pytest.CaptureFixture[str],
    started: dict[str, Any],
    cert_files: tuple[Path, Path],
    tmp_path: Path,
    which: str,
    use_settings: UseSettings,
) -> None:
    bad: Path = tmp_path if which == "directory" else tmp_path / "없는-파일.pem"
    cert: Path = cert_files[0] if which == "key" else bad
    key: Path = bad if which == "key" else cert_files[1]
    use_settings(KRX_HOST="10.1.203.224", KRX_TLS_CERT_FILE=str(cert), KRX_TLS_KEY_FILE=str(key))

    assert str(bad) in refuse_to_serve(capsys, started)


@pytest.mark.parametrize("blank", ["", "   "])
def test_blank_certificate_settings_mean_no_certificate(
    started: dict[str, Any], blank: str, use_settings: UseSettings
) -> None:
    """.env.example 를 그대로 복사하면 두 값이 빈 글자다. 인증서가 없는 것으로 읽는다."""
    use_settings(KRX_HOST="127.0.0.1", KRX_TLS_CERT_FILE=blank, KRX_TLS_KEY_FILE=blank)

    cli.main(["serve"])

    assert get_settings().tls_enabled is False
    assert started["ssl_certfile"] is None


def test_home_folder_in_certificate_path_is_expanded(
    monkeypatch: pytest.MonkeyPatch,
    started: dict[str, Any],
    tmp_path: Path,
    use_settings: UseSettings,
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / "cert.pem").write_text("가짜 인증서")
    (tmp_path / "key.pem").write_text("가짜 열쇠")
    use_settings(KRX_TLS_CERT_FILE="~/cert.pem", KRX_TLS_KEY_FILE="~/key.pem")

    cli.main(["serve"])

    assert started["ssl_certfile"] == str(tmp_path / "cert.pem")


@pytest.mark.parametrize("secret", [None, "", "too-short-secret"])
def test_missing_or_short_session_secret_refuses(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    started: dict[str, Any],
    secret: str | None,
    use_settings: UseSettings,
) -> None:
    if secret is None:
        monkeypatch.delenv("KRX_SESSION_SECRET")
    else:
        monkeypatch.setenv("KRX_SESSION_SECRET", secret)
    use_settings(KRX_HOST="127.0.0.1")

    assert "KRX_SESSION_SECRET" in refuse_to_serve(capsys, started)


@pytest.mark.parametrize("key", [None, "", "too-short-key"])
def test_missing_or_short_telegram_key_refuses(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    started: dict[str, Any],
    key: str | None,
    use_settings: UseSettings,
) -> None:
    if key is None:
        monkeypatch.delenv("KRX_TELEGRAM_KEY")
    else:
        monkeypatch.setenv("KRX_TELEGRAM_KEY", key)
    use_settings(KRX_HOST="127.0.0.1")

    assert "KRX_TELEGRAM_KEY" in refuse_to_serve(capsys, started)


def test_port_already_in_use_refuses(
    started: dict[str, Any], capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cli, "is_port_taken", lambda host, port: True, raising=False)

    assert "이미 쓰이고 있습니다" in refuse_to_serve(capsys, started)


def test_port_is_taken_only_while_someone_listens() -> None:
    with socket.create_server(("127.0.0.1", 0)) as listening:
        port: int = listening.getsockname()[1]
        assert cli.is_port_taken("127.0.0.1", port)
    assert not cli.is_port_taken("127.0.0.1", port)
