"""계정마다 마지막 IP 확인 결과(공인 IP, 허용 여부, 확인한 시각)의 보관."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.models import AccountSecretRow


@dataclass(frozen=True)
class IpCheckRecord:
    """확인하지 않았으면 셋 모두 None 이다. 공인 IP 를 알아내지 못했으면 address 만 None."""

    address: str | None
    allowed: bool | None
    checked_at: datetime | None


def save_ip_check(db: Session, account_id: int, record: IpCheckRecord) -> None:
    row: AccountSecretRow = db.get(AccountSecretRow, account_id) or AccountSecretRow(
        account_id=account_id
    )
    row.ip_address = record.address
    row.ip_allowed = record.allowed
    row.ip_checked_at = record.checked_at
    db.add(row)
    db.commit()


def find_ip_check(db: Session, account_id: int) -> IpCheckRecord:
    row: AccountSecretRow | None = db.get(AccountSecretRow, account_id)
    if row is None:
        return IpCheckRecord(address=None, allowed=None, checked_at=None)
    return IpCheckRecord(
        address=row.ip_address, allowed=row.ip_allowed, checked_at=row.ip_checked_at
    )
