"""공통 설정. 환경변수(KRX_ 접두사) 또는 저장소 루트의 .env 에서 읽는다.

계정마다 다른 값(토스 키, 텔레그램)은 여기에 두지 않는다.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]
MIN_SESSION_SECRET_LENGTH: int = 32


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="KRX_",
        env_file=REPO_ROOT / ".env",
        extra="ignore",
    )

    database_url: str = "postgresql+psycopg://krx:krx@127.0.0.1:54320/krx_trade_scenario"
    host: str = "127.0.0.1"
    port: int = 8200
    # 시험 모드: 주문을 내지 않고 기록과 알림만 남긴다. 실제 주문은 명시적으로 꺼야 나간다.
    dry_run: bool = True
    frontend_dist: Path = REPO_ROOT / "frontend" / "dist"
    # 로그인 세션 토큰의 HMAC 열쇠. 없으면 서버가 뜨지 않는다.
    session_secret: str | None = None
    # 같은 네트워크의 기기에서 접속할 때 쓰는 HTTPS 인증서. 둘 다 있어야 HTTPS 로 뜬다.
    tls_cert_file: Path | None = None
    tls_key_file: Path | None = None

    @field_validator("tls_cert_file", "tls_key_file", mode="before")
    @classmethod
    def read_certificate_path(cls, value: object) -> object:
        """비워 두거나 공백만 넣은 값은 설정하지 않은 것으로, `~` 는 홈 폴더로 읽는다."""
        if isinstance(value, str):
            if value.strip() == "":
                return None
            return Path(value.strip()).expanduser()
        return value

    @property
    def usable_session_secret(self) -> str | None:
        """앞뒤 공백을 뺀 세션 열쇠. 32자보다 짧거나 없으면 None (서버를 띄우면 안 된다)."""
        secret: str = (self.session_secret or "").strip()
        return secret if len(secret) >= MIN_SESSION_SECRET_LENGTH else None

    @property
    def tls_enabled(self) -> bool:
        """서버가 HTTPS 로 뜨는가. 로그인 쿠키의 Secure 여부를 정할 때 쓴다."""
        return self.tls_cert_file is not None and self.tls_key_file is not None


@lru_cache
def get_settings() -> Settings:
    return Settings()
