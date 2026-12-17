#!/usr/bin/env python3
"""work_history 의 이슈 기록을 고친다. 양식과 규칙은 work_history/README.md.

사용 (저장소 루트에서):
  python3 scripts/work_history.py append <번호> "<구간 단계. 이름>" <본문 파일 또는 ->
  python3 scripts/work_history.py pause  <번호> "<사유>"
  python3 scripts/work_history.py resume <번호>
  python3 scripts/work_history.py set    <번호> <이슈 카테고리 | 완료 시간 | PR> <값>

시각은 지금 시각(YYYY-MM-DD HH:MM)이다. 표는 "## 중단" 절 안에서만 고치고,
머리말의 칸은 비어 있을 때만 채운다. 앞의 이력은 바꾸지 않는다. 파이썬 표준 라이브러리만 쓴다.
"""

import sys
from datetime import datetime
from pathlib import Path

RECORD_DIR: Path = Path(__file__).resolve().parent.parent / "work_history"
PAUSE_HEADING: str = "\n## 중단\n"
SETTABLE_CELLS: tuple[str, ...] = ("이슈 카테고리", "완료 시간", "PR")


class RecordError(Exception):
    """기록을 고칠 수 없다. 메시지를 그대로 보여 준다."""


def now_text() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def append_entry(text: str, title: str, body: str, now: str) -> str:
    """이력 맨 아래에 `### <시각> <제목>` 항목을 덧붙인다."""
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


def find_record(number: str, record_dir: Path) -> Path:
    matches: list[Path] = sorted(record_dir.glob(f"{int(number):04d}-*.md"))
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
    raise RecordError("사용법은 scripts/work_history.py 의 맨 위 설명을 본다")


def main(args: list[str], record_dir: Path = RECORD_DIR) -> int:
    try:
        if len(args) < 2:
            raise RecordError("사용법은 scripts/work_history.py 의 맨 위 설명을 본다")
        path: Path = find_record(args[1], record_dir)
        path.write_text(apply_command(args, path.read_text(encoding="utf-8")), encoding="utf-8")
    except (RecordError, ValueError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
