"""토스 키의 보관. 계정의 비밀번호로만 풀린다 (REQUIREMENTS 6장, TRD 7장).

토스 키는 계정마다 새로 만든 무작위 데이터 열쇠로 AES-GCM 암호화하고, 그 데이터 열쇠를
Argon2id(비밀번호, 소금)로 계산한 열쇠로 다시 AES-GCM 으로 감싼다. 두 암호문 모두 덧붙인 자료로
계정 id 를 묶어, 다른 계정의 행으로 옮기면 풀리지 않는다. 풀린 값은 메모리에만 둔다.
"""

import os
from dataclasses import dataclass, field

from argon2.low_level import Type, hash_secret_raw
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.models import AccountSecretRow
from krx_trade_scenario.accounts.service import Account, verify_account_password
from krx_trade_scenario.db import open_db_session

NONCE_LENGTH: int = 12
KEY_LENGTH: int = 32
SALT_LENGTH: int = 16
# argon2-cffi 의 PasswordHasher 기본값과 같다.
ARGON2_TIME_COST: int = 3
ARGON2_MEMORY_KIB: int = 65536
ARGON2_PARALLELISM: int = 4


class TossKey(BaseModel):
    """토스증권 Open API 키 (docs/toss-api.md 1장). repr 에 값이 나오지 않는다."""

    client_id: str = Field(repr=False)
    client_secret: str = Field(repr=False)


@dataclass(frozen=True)
class SealedTossKey:
    """저장소에 두는 형태. 셋 모두 있어야 비밀번호로 풀 수 있다."""

    key_encrypted: bytes
    data_key_wrapped: bytes
    salt: bytes


@dataclass(frozen=True)
class ChosenAccount:
    """고른 계좌. 가리지 않은 계좌번호는 담지 않는다."""

    account_seq: int
    brokerage_account: str


@dataclass(frozen=True)
class UnlockedToss:
    """비밀번호로 푼 토스 키와 고른 계좌. 메모리에만 둔다."""

    key: TossKey = field(repr=False)
    account_seq: int


class WrongPassword(Exception):
    """현재 비밀번호가 맞지 않는다."""


class TossKeyMissing(Exception):
    """계정이 토스 키를 넣지 않았다."""


def derive_password_key(password: str, salt: bytes) -> bytes:
    return hash_secret_raw(
        password.encode(),
        salt,
        time_cost=ARGON2_TIME_COST,
        memory_cost=ARGON2_MEMORY_KIB,
        parallelism=ARGON2_PARALLELISM,
        hash_len=KEY_LENGTH,
        type=Type.ID,
    )


def make_binding(account_id: int, purpose: str) -> bytes:
    """암호문에 덧붙이는 자료. 다른 계정 id 나 다른 용도로는 풀리지 않게 묶는다."""
    return f"account:{account_id}:{purpose}".encode()


def seal(key: bytes, plain: bytes, binding: bytes) -> bytes:
    nonce: bytes = os.urandom(NONCE_LENGTH)
    return nonce + AESGCM(key).encrypt(nonce, plain, binding)


def unseal(key: bytes, sealed: bytes, binding: bytes) -> bytes:
    """풀리지 않으면 cryptography 의 InvalidTag 를 던진다."""
    return AESGCM(key).decrypt(sealed[:NONCE_LENGTH], sealed[NONCE_LENGTH:], binding)


def seal_toss_key(key: TossKey, password: str, account_id: int) -> SealedTossKey:
    data_key: bytes = AESGCM.generate_key(bit_length=KEY_LENGTH * 8)
    salt: bytes = os.urandom(SALT_LENGTH)
    return SealedTossKey(
        key_encrypted=seal(
            data_key, key.model_dump_json().encode(), make_binding(account_id, "toss")
        ),
        data_key_wrapped=seal(
            derive_password_key(password, salt), data_key, make_binding(account_id, "toss-data-key")
        ),
        salt=salt,
    )


def open_toss_key(sealed: SealedTossKey, password: str, account_id: int) -> TossKey:
    """비밀번호가 다르거나 다른 계정의 것이면 InvalidTag 를 던진다."""
    data_key: bytes = unseal(
        derive_password_key(password, sealed.salt),
        sealed.data_key_wrapped,
        make_binding(account_id, "toss-data-key"),
    )
    plain: bytes = unseal(data_key, sealed.key_encrypted, make_binding(account_id, "toss"))
    return TossKey.model_validate_json(plain)


def save_toss_connection(
    db: Session, account_id: int, sealed: SealedTossKey, chosen: ChosenAccount
) -> None:
    """계정의 토스 키와 고른 계좌를 새 값으로 바꿔 저장한다."""
    row: AccountSecretRow = db.get(AccountSecretRow, account_id) or AccountSecretRow(
        account_id=account_id
    )
    row.toss_key_encrypted = sealed.key_encrypted
    row.toss_data_key_wrapped = sealed.data_key_wrapped
    row.salt = sealed.salt
    row.toss_account_seq = chosen.account_seq
    row.brokerage_account = chosen.brokerage_account
    db.add(row)
    db.commit()


def find_brokerage_account(db: Session, account_id: int) -> str | None:
    """저장한 계좌의 가린 번호. 토스 키를 넣지 않았으면 None."""
    row: AccountSecretRow | None = db.get(AccountSecretRow, account_id)
    if row is None or row.toss_key_encrypted is None:
        return None
    return row.brokerage_account


def read_sealed_toss(db: Session, account_id: int) -> tuple[SealedTossKey, int]:
    row: AccountSecretRow | None = db.get(AccountSecretRow, account_id)
    """저장된 암호문과 고른 계좌. 하나라도 비어 있으면 넣지 않은 것으로 보고 TossKeyMissing."""
    if (
        row is None
        or row.toss_key_encrypted is None
        or row.toss_data_key_wrapped is None
        or row.salt is None
        or row.toss_account_seq is None
    ):
        raise TossKeyMissing()
    sealed: SealedTossKey = SealedTossKey(
        row.toss_key_encrypted, row.toss_data_key_wrapped, row.salt
    )
    return sealed, row.toss_account_seq


def open_saved_toss(db: Session, account_id: int, password: str) -> UnlockedToss | None:
    """이미 확인한 비밀번호로 저장된 토스 키를 푼다 (로그인). 넣은 키가 없으면 None."""
    try:
        sealed, account_seq = read_sealed_toss(db, account_id)
    except TossKeyMissing:
        return None
    return UnlockedToss(key=open_toss_key(sealed, password, account_id), account_seq=account_seq)


def require_password(account: Account, password: str) -> None:
    """현재 비밀번호가 틀리면 WrongPassword (앱이 403 으로 바꾼다). 틀린 시도는 잠금 횟수에 센다.

    잠긴 계정이면 AccountLocked. 비밀번호를 다시 받는 곳은 모두 이것으로 확인한다.
    """
    if not verify_account_password(account, password):
        raise WrongPassword()


def unlock_toss_key(account: Account, password: str) -> UnlockedToss:
    """세션 없이 현재 비밀번호로 계정의 토스 키를 푼다. 명령줄(과거 자료 모으기)이 쓴다.

    비밀번호가 틀리면 WrongPassword (틀린 횟수에 센다), 잠긴 계정이면 AccountLocked,
    넣은 키가 없으면 TossKeyMissing. 비밀번호가 맞는데 풀리지 않으면(암호문이 손상됨)
    cryptography 의 InvalidTag. 화면의 요청은 toss_access 의 두 길을 쓴다.
    """
    require_password(account, password)
    with open_db_session() as db:
        sealed, account_seq = read_sealed_toss(db, account.id)
    return UnlockedToss(key=open_toss_key(sealed, password, account.id), account_seq=account_seq)
