"""공통 설정. 환경변수(KRX_ 접두사) 또는 저장소 루트의 .env 에서 읽는다.

계정마다 다른 값(토스 키, 텔레그램)은 여기에 두지 않는다.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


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


@lru_cache
def get_settings() -> Settings:
    return Settings()
