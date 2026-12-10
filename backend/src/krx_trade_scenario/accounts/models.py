"""계정, 로그인 세션, 계정의 비밀 정보 테이블."""

from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Integer, LargeBinary, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from krx_trade_scenario.db import Base


class AccountRow(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    login_id: Mapped[str] = mapped_column(String(64), unique=True)
    password_hash: Mapped[str] = mapped_column(String(256))
    role: Mapped[str] = mapped_column(String(16))
    suspended: Mapped[bool] = mapped_column(Boolean, default=False)
    # 잠기기 전까지 연속으로 틀린 횟수. 잠글 때와 맞혔을 때 0 으로 돌아간다.
    failed_logins: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)


class SessionRow(Base):
    """로그인한 세션. id 는 쿠키 토큰 자체가 아니라 그 HMAC 값이다."""

    __tablename__ = "sessions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    account_id: Mapped[int] = mapped_column(
        ForeignKey("accounts.id", ondelete="CASCADE"), index=True
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class AccountSecretRow(Base):
    """계정마다 한 줄. 비밀 정보는 암호화된 형태로만 둔다. 마지막 IP 확인 결과도 여기 둔다."""

    __tablename__ = "account_secrets"

    account_id: Mapped[int] = mapped_column(
        ForeignKey("accounts.id", ondelete="CASCADE"), primary_key=True
    )
    # 무작위 데이터 열쇠로 암호화한 토스 키. nonce 12바이트 + AES-GCM 암호문.
    toss_key_encrypted: Mapped[bytes | None] = mapped_column(LargeBinary, default=None)
    # Argon2id(비밀번호, salt)로 계산한 열쇠로 감싼 데이터 열쇠. nonce 12바이트 + AES-GCM 암호문.
    toss_data_key_wrapped: Mapped[bytes | None] = mapped_column(LargeBinary, default=None)
    salt: Mapped[bytes | None] = mapped_column(LargeBinary, default=None)
    # 고른 계좌의 accountSeq. 계좌를 지정하는 X-Tossinvest-Account 머리말에 넣는다.
    toss_account_seq: Mapped[int | None] = mapped_column(Integer, default=None)
    # 고른 계좌의 가린 번호. 가리지 않은 번호는 저장하지 않는다.
    brokerage_account: Mapped[str | None] = mapped_column(Text, default=None)
    # 서버 열쇠(KRX_TELEGRAM_KEY)로 암호화한 봇 토큰과 대화방 ID. nonce 12바이트 + AES-GCM 암호문.
    telegram_encrypted: Mapped[bytes | None] = mapped_column(LargeBinary, default=None)
    # 마지막 IP 확인의 공인 IP (알아내지 못했으면 None), 허용 여부, 확인한 시각.
    ip_address: Mapped[str | None] = mapped_column(Text, default=None)
    ip_allowed: Mapped[bool | None] = mapped_column(Boolean, default=None)
    ip_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
