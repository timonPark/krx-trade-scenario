"""계정마다 다른 비밀 정보의 보관.

텔레그램 정보는 서버 열쇠(KRX_TELEGRAM_KEY)로 AES-GCM 암호화한다. 사용자가 비밀번호를 넣지 않은
때에도 알림을 보내야 하기 때문이다 (TRD 7장). 덧붙인 자료로 계정 id 를 묶어, 다른 계정의 행으로
옮긴 암호문은 풀리지 않는다.
"""

import hashlib
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from pydantic import BaseModel
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.models import AccountSecretRow
from krx_trade_scenario.config import get_settings

NONCE_LENGTH: int = 12


class TelegramDestination(BaseModel):
    """알림을 받는 곳: 봇 토큰과 대화방 ID."""

    bot_token: str
    chat_id: str


def make_telegram_cipher() -> AESGCM:
    """서버 열쇠로 만든 암호기. 열쇠가 없으면 빈 열쇠로 계속하지 않고 멈춘다."""
    key: str | None = get_settings().usable_telegram_key
    if key is None:
        raise RuntimeError("KRX_TELEGRAM_KEY 가 없거나 32자보다 짧습니다.")
    return AESGCM(hashlib.sha256(key.encode()).digest())


def make_account_binding(account_id: int) -> bytes:
    """암호문에 덧붙이는 자료. 다른 계정 id 로는 풀리지 않게 묶는다."""
    return f"account:{account_id}:telegram".encode()


def encrypt_telegram_destination(destination: TelegramDestination, account_id: int) -> bytes:
    nonce: bytes = os.urandom(NONCE_LENGTH)
    plain: bytes = destination.model_dump_json().encode()
    return nonce + make_telegram_cipher().encrypt(nonce, plain, make_account_binding(account_id))


def decrypt_telegram_destination(sealed: bytes, account_id: int) -> TelegramDestination:
    """풀리지 않으면 cryptography 의 InvalidTag 를 던진다."""
    nonce, body = sealed[:NONCE_LENGTH], sealed[NONCE_LENGTH:]
    plain: bytes = make_telegram_cipher().decrypt(nonce, body, make_account_binding(account_id))
    return TelegramDestination.model_validate_json(plain)


def save_telegram_destination(
    db: Session, account_id: int, destination: TelegramDestination
) -> None:
    """계정의 텔레그램 정보를 새 값으로 바꿔 저장한다."""
    row: AccountSecretRow = db.get(AccountSecretRow, account_id) or AccountSecretRow(
        account_id=account_id
    )
    row.telegram_encrypted = encrypt_telegram_destination(destination, account_id)
    db.add(row)
    db.commit()


def load_telegram_destination(db: Session, account_id: int) -> TelegramDestination | None:
    """저장된 텔레그램 정보를 풀어 돌려준다. 저장한 적이 없으면 None."""
    row: AccountSecretRow | None = db.get(AccountSecretRow, account_id)
    if row is None or row.telegram_encrypted is None:
        return None
    return decrypt_telegram_destination(row.telegram_encrypted, account_id)


def has_telegram_destination(db: Session, account_id: int) -> bool:
    row: AccountSecretRow | None = db.get(AccountSecretRow, account_id)
    return row is not None and row.telegram_encrypted is not None
