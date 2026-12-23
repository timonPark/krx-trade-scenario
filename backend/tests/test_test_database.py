"""작업 폴더마다 테스트 DB (#156)."""

import re
from pathlib import Path

from tests.conftest import TEST_DATABASE_BASE, database_name_for


def test_본_작업_폴더는_기본_이름을_쓴다(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()
    assert database_name_for(tmp_path) == TEST_DATABASE_BASE


def test_worktree_작업_폴더는_다른_이름을_늘_같게_쓴다(tmp_path: Path) -> None:
    first: Path = tmp_path / "a"
    second: Path = tmp_path / "b"
    for root in (first, second):
        root.mkdir()
        (root / ".git").write_text("gitdir: /somewhere\n")
    name: str = database_name_for(first)
    assert name != TEST_DATABASE_BASE and name == database_name_for(first)
    assert name != database_name_for(second)
    assert re.fullmatch(r"[a-z0-9_]{1,63}", name)


def test_나눠_도는_워커마다_다른_이름을_쓴다(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()
    assert database_name_for(tmp_path, "gw0") == f"{TEST_DATABASE_BASE}_gw0"
    assert database_name_for(tmp_path, "gw1") == f"{TEST_DATABASE_BASE}_gw1"
