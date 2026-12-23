"""scripts/work_history.py (저장소의 작업 도구) 의 테스트. 기록 파일은 임시 폴더에 만든다."""

import importlib.util
import re
from pathlib import Path
from types import ModuleType

import pytest

from krx_trade_scenario.config import REPO_ROOT


def load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "work_history", REPO_ROOT / "scripts" / "work_history.py"
    )
    assert spec is not None and spec.loader is not None
    module: ModuleType = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


wh: ModuleType = load_script()
NOW: str = "2026-12-09 18:30"
RECORD: str = """# #7 텔레그램 알림 설정

| 항목 | 값 |
|---|---|
| 이슈 | https://example.invalid/issues/7 |
| 이슈 카테고리 | |
| 완료 시간 | |
| PR | |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-09 10:00 | 질문의 답 대기 | 2026-12-09 10:05 |

## 이력

### 2026-12-09 09:00 before 1. 이슈 식별자 받기

7번.

### 2026-12-09 11:00 FEAT 4. 리뷰 검증

| 지적한 도구 | 파일:줄 | 내용 | 판정 | 확인한 것 / 부적합 이유 |
|---|---|---|---|---|
| Codex | a.py:1 | 내용 | 적합 | |
"""


def test_append_adds_an_entry_at_the_end_and_keeps_earlier_ones() -> None:
    result: str = wh.append_entry(RECORD, "after 1. 테스트·검사 통과", "모두 통과.\n", NOW)

    assert result.startswith(RECORD)
    assert result.endswith("\n### 2026-12-09 18:30 after 1. 테스트·검사 통과\n\n모두 통과.\n")


def test_pause_adds_a_row_to_the_pause_table_only() -> None:
    result: str = wh.add_pause(RECORD, "after 3. PR 확인 대기", NOW)

    assert (
        "| 2026-12-09 10:05 |\n| 2026-12-09 18:30 | after 3. PR 확인 대기 | |\n\n## 이력" in result
    )
    assert result.count("| 2026-12-09 18:30 |") == 1
    assert result.split("## 이력")[1] == RECORD.split("## 이력")[1]


def test_resume_fills_the_last_open_pause_row_only() -> None:
    paused: str = wh.add_pause(RECORD, "after 3. PR 확인 대기", "2026-12-09 18:00")

    result: str = wh.fill_resume(paused, NOW)

    assert "| 2026-12-09 18:00 | after 3. PR 확인 대기 | 2026-12-09 18:30 |" in result
    assert "| Codex | a.py:1 | 내용 | 적합 | |" in result


def test_resume_without_an_open_pause_fails() -> None:
    with pytest.raises(wh.RecordError, match="재개 시간이 빈 중단"):
        wh.fill_resume(RECORD, NOW)


def test_set_fills_an_empty_header_cell() -> None:
    result: str = wh.set_header(RECORD, "PR", "https://example.invalid/pull/9")

    assert "| PR | https://example.invalid/pull/9 |" in result
    assert "| 완료 시간 | |" in result


def test_set_fills_a_cell_that_holds_only_spaces() -> None:
    spaced: str = RECORD.replace("| PR | |", "| PR |  |")

    result: str = wh.set_header(spaced, "PR", "https://example.invalid/pull/9")

    assert "| PR | https://example.invalid/pull/9 |" in result


def test_resume_fills_a_resume_cell_that_holds_only_spaces() -> None:
    paused: str = wh.add_pause(RECORD, "after 3. PR 확인 대기", "2026-12-09 18:00")
    spaced: str = paused.replace("| after 3. PR 확인 대기 | |", "| after 3. PR 확인 대기 |  |")

    result: str = wh.fill_resume(spaced, NOW)

    assert "| 2026-12-09 18:00 | after 3. PR 확인 대기 | 2026-12-09 18:30 |" in result


def test_set_refuses_to_change_a_filled_cell() -> None:
    filled: str = wh.set_header(RECORD, "이슈 카테고리", "FEAT")

    with pytest.raises(wh.RecordError, match="이미 채워져"):
        wh.set_header(filled, "이슈 카테고리", "FIX")


def test_set_refuses_cells_outside_the_three() -> None:
    with pytest.raises(wh.RecordError, match="채울 수 있는 칸"):
        wh.set_header(RECORD, "이슈", "https://example.invalid/issues/8")


def test_command_line_finds_the_record_by_issue_number(tmp_path: Path) -> None:
    record: Path = tmp_path / "0007-telegram.md"
    record.write_text(RECORD, encoding="utf-8")

    assert wh.main(["pause", "7", "질문의 답 대기"], tmp_path) == 0
    assert wh.main(["resume", "7"], tmp_path) == 0
    assert wh.main(["set", "7", "완료 시간", NOW], tmp_path) == 0
    body: Path = tmp_path / "body.md"
    body.write_text("본문 한 줄.\n", encoding="utf-8")
    assert wh.main(["append", "7", "after 6. 최종 기록", str(body)], tmp_path) == 0

    text: str = record.read_text(encoding="utf-8")
    assert "| 완료 시간 | 2026-12-09" in text
    assert text.count("| 질문의 답 대기 |") == 2
    assert text.endswith(" after 6. 최종 기록\n\n본문 한 줄.\n")


def test_command_line_reports_a_missing_record(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert wh.main(["resume", "8"], tmp_path) == 1
    assert "#8 의 기록 파일이 없다" in capsys.readouterr().err


URL: str = "https://example.invalid/issues/12"
NEW: list[str] = ["new", "12", "login-screen", "로그인 화면", URL]


def documented_form() -> str:
    """work_history/README.md 의 양식에서 이력 항목의 본보기를 빼고, 나중에 채우는 칸을 비운 것."""
    readme: str = (REPO_ROOT / "work_history" / "README.md").read_text(encoding="utf-8")
    form: str = readme.split("```markdown\n# #<번호>")[1].split("\n### ")[0]
    return "# #<번호>" + re.sub(r"\| <[^|]*채운다> \|", "| |", form)


def test_new_creates_the_documented_form_and_prints_its_path(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(wh, "now_text", lambda: NOW)

    assert wh.main(NEW, tmp_path) == 0

    record: Path = tmp_path / "0012-login-screen.md"
    assert capsys.readouterr().out == f"{record}\n"
    expected: str = documented_form()
    for blank, value in {
        "<번호>": "12",
        "<영문 이름>": "login-screen",
        "<이슈 제목>": "로그인 화면",
        "<이슈 주소>": URL,
        "<YYYY-MM-DD HH:MM>": NOW,
    }.items():
        expected = expected.replace(blank, value)
    assert record.read_text(encoding="utf-8") == expected


def test_the_four_commands_work_on_a_new_record(tmp_path: Path) -> None:
    body: Path = tmp_path / "body.md"
    body.write_text("본문 한 줄.\n", encoding="utf-8")
    assert wh.main(NEW, tmp_path) == 0

    assert wh.main(["append", "12", "before 1. 이슈 식별자 받기", str(body)], tmp_path) == 0
    assert wh.main(["pause", "12", "질문의 답 대기"], tmp_path) == 0
    assert wh.main(["resume", "12"], tmp_path) == 0
    for cell, value in (("이슈 카테고리", "FEAT"), ("완료 시간", NOW), ("PR", URL)):
        assert wh.main(["set", "12", cell, value], tmp_path) == 0

    text: str = (tmp_path / "0012-login-screen.md").read_text(encoding="utf-8")
    assert re.search(r"\n\| [\d-]+ [\d:]+ \| 질문의 답 대기 \| [\d-]+ [\d:]+ \|\n\n## 이력\n", text)
    assert "| 이슈 카테고리 | FEAT |" in text
    assert text.endswith(" before 1. 이슈 식별자 받기\n\n본문 한 줄.\n")


@pytest.mark.parametrize("name", ["login-screen", "other-name"])
def test_new_refuses_a_number_that_already_has_a_record(
    name: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    record: Path = tmp_path / "0012-login-screen.md"
    record.write_text(RECORD, encoding="utf-8")

    assert wh.main(["new", "12", name, "로그인 화면", URL], tmp_path) == 1

    assert "이미 있다" in capsys.readouterr().err
    assert list(tmp_path.iterdir()) == [record]
    assert record.read_text(encoding="utf-8") == RECORD


@pytest.mark.parametrize(
    ("position", "value", "reason"),
    [
        (1, "12a", "번호는 숫자"),
        (1, "-12", "번호는 숫자"),
        (1, "１２", "번호는 숫자"),
        (2, "", "영문 이름은"),
        (2, "Login", "영문 이름은"),
        (2, "로그인", "영문 이름은"),
        (2, "login_screen", "영문 이름은"),
        (2, "../login", "영문 이름은"),
        (2, "login\n", "영문 이름은"),
        (2, "-login", "영문 이름은"),
        (2, "login-", "영문 이름은"),
        (2, "login--screen", "영문 이름은"),
        (2, "a" * 31, "영문 이름은"),
        (3, "", "이슈 제목은"),
        (3, "  ", "이슈 제목은"),
        (3, "첫 줄\n둘째 줄", "이슈 제목은"),
        (4, "", "이슈 주소에는"),
        (4, "https://example.invalid/a b", "이슈 주소에는"),
        (4, "https://example.invalid/a|b", "이슈 주소에는"),
        (3, "깨진 글자 \udcff", "surrogates not allowed"),
    ],
)
def test_new_refuses_a_bad_value(
    position: int, value: str, reason: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    args: list[str] = [*NEW[:position], value, *NEW[position + 1 :]]

    assert wh.main(args, tmp_path) == 1

    assert reason in capsys.readouterr().err
    assert list(tmp_path.iterdir()) == []


def test_new_reads_a_number_with_leading_zeros_as_the_same_issue(tmp_path: Path) -> None:
    assert wh.main(["new", "0012", *NEW[2:]], tmp_path) == 0

    record: Path = tmp_path / "0012-login-screen.md"
    text: str = record.read_text(encoding="utf-8")
    assert text.startswith("# #12 로그인 화면\n")
    assert "| issue/12-login-screen |" in text
    assert wh.main(NEW, tmp_path) == 1


@pytest.mark.parametrize("args", [NEW[:4], [*NEW, "남는 값"]])
def test_new_refuses_a_wrong_count_of_values(
    args: list[str], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert wh.main(args, tmp_path) == 1

    assert "사용법" in capsys.readouterr().err
    assert list(tmp_path.iterdir()) == []


def test_new_accepts_a_name_of_thirty_letters(tmp_path: Path) -> None:
    assert wh.main(["new", "12", "a" * 30, "로그인 화면", URL], tmp_path) == 0


@pytest.mark.parametrize(
    "title",
    [
        "before 1-5. 준비",
        "before 7, 8. 카테고리와 과거 기록",
        "DOCS 1 · after 1. 문서와 검사",
        "before 1–5. 준비",
        "after 3~4. PR 확인",
        "FEAT 3 & 4. 리뷰",
        "FEAT 3/4. 리뷰",
        "before 7과 8. 확정",
        "before 7와 before 8. 확정",
        "before 7 및 8. 확정",
        "before 5단계와 6단계",
        "before 7, 8과 9",
        "before 1-5 준비",
        "feat 3-5",
    ],
)
def test_append_refuses_a_title_that_joins_steps(
    title: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    record: Path = tmp_path / "0007-telegram.md"
    record.write_text(RECORD, encoding="utf-8")
    body: Path = tmp_path / "body.md"
    body.write_text("본문 한 줄.\n", encoding="utf-8")

    assert wh.main(["append", "7", title, str(body)], tmp_path) == 1

    assert title in capsys.readouterr().err
    assert record.read_text(encoding="utf-8") == RECORD


@pytest.mark.parametrize(
    "title",
    [
        "after 1. 테스트 3-5 통과",
        "after 2. 커밋 · 푸시 · PR",
        "before 10. 열째 단계",
        "PR 확인 뒤 고친 것",
        "after 4 - 2026-12-23 머지",
        "after 4 - 12월 23일 머지",
        "before 6 - 2가지 질문",
        "after 5, 2차 회고",
    ],
)
def test_append_accepts_a_title_of_one_step_or_none(title: str) -> None:
    assert wh.append_entry(RECORD, title, "본문.", NOW).endswith(f" {title}\n\n본문.\n")


def test_append_works_on_a_record_that_already_has_a_joined_title() -> None:
    earlier: str = RECORD.replace("before 1. 이슈 식별자 받기", "before 1~5. 준비")

    assert wh.append_entry(earlier, "after 1. 테스트·검사 통과", "통과.", NOW).startswith(earlier)
