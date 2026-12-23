#!/usr/bin/env python3
"""work_history 의 이슈 기록을 만들고 고친다. 양식과 규칙은 work_history/README.md.

사용 (저장소 루트에서):
  python3 scripts/work_history.py new    <번호> <영문 이름> "<이슈 제목>" <이슈 주소>
  python3 scripts/work_history.py append <번호> "<구간 단계. 이름>" <본문 파일 또는 ->
  python3 scripts/work_history.py pause  <번호> "<사유>"
  python3 scripts/work_history.py resume <번호>
  python3 scripts/work_history.py set    <번호> <이슈 카테고리 | 완료 시간 | PR> <값>

시각은 지금 시각(YYYY-MM-DD HH:MM)이다. 표는 "## 중단" 절 안에서만 고치고,
머리말의 칸은 비어 있을 때만 채운다. 앞의 이력은 바꾸지 않는다. 단계마다 항목을 따로 남긴다:
append 는 여러 단계를 묶은 제목("before 1-5.")을 받지 않는다. 파이썬 표준 라이브러리만 쓴다.
"""

import re
import sys
from datetime import datetime
from pathlib import Path

RECORD_DIR: Path = Path(__file__).resolve().parent.parent / "work_history"
PAUSE_HEADING: str = "\n## 중단\n"
SETTABLE_CELLS: tuple[str, ...] = ("이슈 카테고리", "완료 시간", "PR")
USAGE: str = "사용법은 scripts/work_history.py 의 맨 위 설명을 본다"
MAX_NAME_LENGTH: int = 30
# work_history/README.md 의 "양식"과 같다. 어긋나면 테스트가 실패한다.
RECORD_FORM: str = """# #{number} {title}

| 항목 | 값 |
|---|---|
| 이슈 | {url} |
| 브랜치 | issue/{number}-{name} |
| 이슈 카테고리 | |
| 시작 시간 | {now} |
| 완료 시간 | |
| PR | |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|

## 이력
"""
STEP_SECTION: str = r"(?:before|after|feat|fix|refactor|data|docs|chore|research)\s*"
STEP_JOINER: str = r"(?:[-–~,·&/과와및]\s*)+"
# 번호 뒤에 다른 낱말이 붙으면 단계 번호가 아니다: "after 5, 2차 회고" 는 단계 하나다.
JOINED_STEPS: re.Pattern[str] = re.compile(
    rf"(?<![a-z]){STEP_SECTION}[0-9]{{1,2}}\s*(?:단계)?\s*{STEP_JOINER}"
    rf"(?:{STEP_SECTION})?[0-9]{{1,2}}(?=단계|[과와및]|\W|$)",
    re.IGNORECASE,
)


class RecordError(Exception):
    """기록을 만들거나 고칠 수 없다. 메시지를 그대로 보여 준다."""


def now_text() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def check_new_values(number: str, name: str, title: str, url: str) -> None:
    """새 기록에 넣을 수 없는 값이면 이유를 알리며 실패한다."""
    if not re.fullmatch(r"[0-9]+", number):
        raise RecordError(f"이슈 번호는 숫자다: {number}")
    if len(name) > MAX_NAME_LENGTH or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
        raise RecordError(
            f"영문 이름은 소문자와 숫자를 - 로 잇고 {MAX_NAME_LENGTH}자까지 쓴다: {name}"
        )
    if not title.strip() or title.splitlines() != [title]:
        raise RecordError("이슈 제목은 비우지 않고 한 줄로 쓴다")
    if not re.fullmatch(r"[^\s|]+", url):
        raise RecordError(f"이슈 주소에는 공백과 | 를 쓰지 않고, 비우지 않는다: {url}")


def new_record_text(number: int, name: str, title: str, url: str, now: str) -> str:
    return RECORD_FORM.format(number=number, name=name, title=title, url=url, now=now)


def create_record(number: str, name: str, title: str, url: str, record_dir: Path) -> Path:
    """양식대로 새 기록 파일을 만든다. 같은 번호의 기록이 있으면 실패한다."""
    check_new_values(number, name, title, url)
    existing: list[Path] = records_of(number, record_dir)
    if existing:
        raise RecordError(f"#{int(number)} 의 기록 파일이 이미 있다: {existing[0]}")
    path: Path = record_dir / f"{int(number):04d}-{name}.md"
    # 바이트로 먼저 바꾼다: 쓸 수 없는 글자가 있을 때 빈 파일이 남지 않는다.
    content: bytes = new_record_text(int(number), name, title, url, now_text()).encode("utf-8")
    # "x": 위에서 본 뒤에 같은 파일이 생겼어도 덮어쓰지 않는다.
    with path.open("xb") as file:
        file.write(content)
    return path


def reject_joined_steps(title: str) -> None:
    """제목의 첫 마침표 앞에 두 단계 번호가 묶여 있으면 실패한다."""
    if JOINED_STEPS.search(title.split(".", 1)[0]):
        raise RecordError(
            f"제목이 여러 단계를 묶었다: {title}\n단계마다, 그 단계가 끝날 때 항목을 하나씩 남긴다"
        )


def append_entry(text: str, title: str, body: str, now: str) -> str:
    """이력 맨 아래에 `### <시각> <제목>` 항목을 덧붙인다."""
    reject_joined_steps(title)
    earlier: str = text.rstrip("\n")
    return f"{earlier}\n\n### {now} {title}\n\n{body.strip()}\n"


def split_pause_section(text: str) -> tuple[str, str, str]:
    """(중단 절 앞, 중단 절, 중단 절 뒤). 중단 절은 다음 `## ` 제목 앞까지다."""
    start: int = text.find(PAUSE_HEADING)
    if start < 0:
        raise RecordError("기록에 '## 중단' 절이 없다")
    body_start: int = start + len(PAUSE_HEADING)
    end: int = text.find("\n## ", body_start)
    end = len(text) if end < 0 else end
    return text[:body_start], text[body_start:end], text[end:]


def add_pause(text: str, reason: str, now: str) -> str:
    """중단 표의 마지막 줄 다음에 `| 시각 | 사유 | |` 를 더한다."""
    before, section, after = split_pause_section(text)
    lines: list[str] = section.split("\n")
    last_row: int = max(i for i, line in enumerate(lines) if line.startswith("|"))
    lines.insert(last_row + 1, f"| {now} | {reason} | |")
    return before + "\n".join(lines) + after


def fill_resume(text: str, now: str) -> str:
    """중단 표에서 재개 시간이 빈 마지막 줄을 지금 시각으로 채운다."""
    before, section, after = split_pause_section(text)
    lines: list[str] = section.split("\n")
    open_rows: list[int] = [i for i, line in enumerate(lines) if without_blank_last_cell(line)]
    if not open_rows:
        raise RecordError("재개 시간이 빈 중단 줄이 없다")
    row: int = open_rows[-1]
    lines[row] = f"{without_blank_last_cell(lines[row])} {now} |"
    return before + "\n".join(lines) + after


def without_blank_last_cell(line: str) -> str | None:
    """표의 줄에서 마지막 칸이 비어 있으면(공백만 있어도) 그 칸을 뺀 앞부분을, 아니면 None 을 돌려준다."""
    stripped: str = line.rstrip()
    if not stripped.endswith("|"):
        return None
    head, _, last = stripped[:-1].rpartition("|")
    return f"{head}|" if head and not last.strip() else None


def set_header(text: str, cell: str, value: str) -> str:
    """머리말 표의 빈 칸을 채운다. 이미 채워진 칸은 바꾸지 않는다."""
    if cell not in SETTABLE_CELLS:
        raise RecordError(f"채울 수 있는 칸은 {', '.join(SETTABLE_CELLS)} 이다: {cell}")
    header, rest = text.split(PAUSE_HEADING, 1) if PAUSE_HEADING in text else (text, None)
    prefix: str = f"| {cell} |"
    lines: list[str] = header.split("\n")
    row: int = next((i for i, line in enumerate(lines) if line.startswith(prefix)), -1)
    if row < 0:
        raise RecordError(f"머리말에 '{cell}' 칸이 없다")
    if without_blank_last_cell(lines[row]) != prefix:
        raise RecordError(f"'{cell}' 칸은 이미 채워져 있다: {lines[row]}")
    lines[row] = f"{prefix} {value} |"
    joined: str = "\n".join(lines)
    return joined if rest is None else joined + PAUSE_HEADING + rest


def records_of(number: str, record_dir: Path) -> list[Path]:
    return sorted(record_dir.glob(f"{int(number):04d}-*.md"))


def find_record(number: str, record_dir: Path) -> Path:
    matches: list[Path] = records_of(number, record_dir)
    if len(matches) != 1:
        raise RecordError(
            f"#{number} 의 기록 파일이 없다"
            if not matches
            else f"#{number} 의 기록 파일이 여럿이다"
        )
    return matches[0]


def read_body(source: str) -> str:
    return sys.stdin.read() if source == "-" else Path(source).read_text(encoding="utf-8")


def apply_command(args: list[str], text: str) -> str:
    command: str = args[0]
    if command == "append" and len(args) == 4:
        return append_entry(text, args[2], read_body(args[3]), now_text())
    if command == "pause" and len(args) == 3:
        return add_pause(text, args[2], now_text())
    if command == "resume" and len(args) == 2:
        return fill_resume(text, now_text())
    if command == "set" and len(args) == 4:
        return set_header(text, args[2], args[3])
    raise RecordError(USAGE)


def edit_record(args: list[str], record_dir: Path) -> None:
    path: Path = find_record(args[1], record_dir)
    path.write_text(apply_command(args, path.read_text(encoding="utf-8")), encoding="utf-8")


def main(args: list[str], record_dir: Path = RECORD_DIR) -> int:
    try:
        if len(args) < 2:
            raise RecordError(USAGE)
        if args[0] != "new":
            edit_record(args, record_dir)
        elif len(args) == 5:
            print(create_record(args[1], args[2], args[3], args[4], record_dir))
        else:
            raise RecordError(USAGE)
    except (RecordError, ValueError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
