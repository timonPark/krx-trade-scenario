"""공통 설정. 환경변수(KRX_ 접두사) 또는 저장소 루트의 .env 에서 읽는다.

계정마다 다른 값(토스 키, 텔레그램)은 여기에 두지 않는다.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, ValidationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]
MIN_SESSION_SECRET_LENGTH: int = 32
MIN_TELEGRAM_KEY_LENGTH: int = 32
REAL_TELEGRAM_BASE_URL: str = "https://api.telegram.org"
REAL_TOSS_BASE_URL: str = "https://openapi.tossinvest.com"
REAL_PUBLIC_IP_URL: str = "https://api.ipify.org"
REAL_DART_BASE_URL: str = "https://opendart.fss.or.kr"
REAL_NAVER_BASE_URL: str = "https://m.stock.naver.com"
# 바깥 서비스 주소 설정과, 비워 두었을 때 쓰는 실제 주소.
REAL_SERVICE_URLS: dict[str, str] = {
    "telegram_base_url": REAL_TELEGRAM_BASE_URL,
    "toss_base_url": REAL_TOSS_BASE_URL,
    "public_ip_url": REAL_PUBLIC_IP_URL,
    "dart_base_url": REAL_DART_BASE_URL,
    "naver_base_url": REAL_NAVER_BASE_URL,
}
# 뒤에 경로를 붙이는 바탕 주소. 끝의 `/` 를 뗀다. 그대로 부르는 주소(공인 IP)는 떼지 않는다.
BASE_URL_FIELDS: frozenset[str] = frozenset(
    {"telegram_base_url", "toss_base_url", "dart_base_url", "naver_base_url"}
)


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
    # 동시에 도는 작성 가능 판정의 수. 넘는 요청은 차례를 기다린다.
    judging_limit: int = Field(default=1, ge=1)
    frontend_dist: Path = REPO_ROOT / "frontend" / "dist"
    # 로그인 세션 토큰의 HMAC 열쇠. 없으면 서버가 뜨지 않는다.
    session_secret: str | None = None
    # 같은 네트워크의 기기에서 접속할 때 쓰는 HTTPS 인증서. 둘 다 있어야 HTTPS 로 뜬다.
    tls_cert_file: Path | None = None
    tls_key_file: Path | None = None
    # 계정마다 넣은 텔레그램 정보를 암호화하는 서버 열쇠. 없으면 서버가 뜨지 않는다.
    telegram_key: str | None = None
    # 텔레그램 Bot API 의 주소. 테스트는 가짜 서버를 가리킨다.
    telegram_base_url: str = REAL_TELEGRAM_BASE_URL
    # 토스증권 Open API 의 주소. 테스트는 가짜 서버를 가리킨다.
    toss_base_url: str = REAL_TOSS_BASE_URL
    # 이 PC 의 공인 IP 를 평문으로 돌려주는 바깥 서비스. 테스트는 가짜 서버를 가리킨다.
    public_ip_url: str = REAL_PUBLIC_IP_URL
    # DART Open API 키 (docs/dart-api.md). 모든 계정이 함께 쓴다.
    # 없어도 서버는 뜨고 재무·공시만 비운다.
    dart_key: str | None = None
    # DART Open API 의 주소. 테스트는 가짜 서버를 가리킨다.
    dart_base_url: str = REAL_DART_BASE_URL
    # 네이버 증권(수급)의 주소 (docs/naver-api.md). 테스트는 가짜 서버를 가리킨다.
    naver_base_url: str = REAL_NAVER_BASE_URL

    @field_validator("tls_cert_file", "tls_key_file", mode="before")
    @classmethod
    def read_certificate_path(cls, value: object) -> object:
        """비워 두거나 공백만 넣은 값은 설정하지 않은 것으로, `~` 는 홈 폴더로 읽는다."""
        if isinstance(value, str):
            if value.strip() == "":
                return None
            return Path(value.strip()).expanduser()
        return value

    @field_validator(*REAL_SERVICE_URLS, mode="before")
    @classmethod
    def read_service_url(cls, value: object, info: ValidationInfo) -> object:
        """앞뒤 공백을 빼고, 비워 두면 실제 주소다. 바탕 주소는 끝의 `/` 를 뗀다."""
        if not isinstance(value, str):
            return value
        url: str = value.strip()
        if info.field_name in BASE_URL_FIELDS:
            url = url.rstrip("/")
        return url or REAL_SERVICE_URLS[str(info.field_name)]

    @property
    def usable_session_secret(self) -> str | None:
        """앞뒤 공백을 뺀 세션 열쇠. 32자보다 짧거나 없으면 None (서버를 띄우면 안 된다)."""
        secret: str = (self.session_secret or "").strip()
        return secret if len(secret) >= MIN_SESSION_SECRET_LENGTH else None

    @property
    def usable_telegram_key(self) -> str | None:
        """앞뒤 공백을 뺀 텔레그램 열쇠. 32자보다 짧거나 없으면 None (서버를 띄우면 안 된다)."""
        key: str = (self.telegram_key or "").strip()
        return key if len(key) >= MIN_TELEGRAM_KEY_LENGTH else None

    @property
    def usable_dart_key(self) -> str | None:
        """앞뒤 공백을 뺀 DART 키. 비어 있으면 None (재무·공시를 받지 않는다)."""
        return (self.dart_key or "").strip() or None

    @property
    def tls_enabled(self) -> bool:
        """서버가 HTTPS 로 뜨는가. 로그인 쿠키의 Secure 여부를 정할 때 쓴다."""
        return self.tls_cert_file is not None and self.tls_key_file is not None


@lru_cache
def get_settings() -> Settings:
    return Settings()
