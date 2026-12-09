"""함수 하나가 20줄을 넘으면 실패한다 (CLAUDE.md 코드 규칙 2).

센 줄: `def` 줄부터 함수 끝까지. 빈 줄, 주석만 있는 줄, docstring 은 세지 않는다.
화면의 oxlint `max-lines-per-function` (빈 줄과 주석 제외)과 같은 기준이다.
Alembic 이 만들어 낸 migrations/versions/ 는 보지 않는다.

사용: uv run python scripts/check_function_length.py [폴더 ...]   (기본: src tests scripts)
"""

import ast
import sys
from collections.abc import Iterator
from pathlib import Path

MAX_LINES: int = 20
DEFAULT_ROOTS: tuple[str, ...] = ("src", "tests", "scripts")
FunctionNode = ast.FunctionDef | ast.AsyncFunctionDef


def docstring_lines(node: FunctionNode) -> set[int]:
    first: ast.stmt | None = node.body[0] if node.body else None
    is_docstring: bool = (
        isinstance(first, ast.Expr)
        and isinstance(first.value, ast.Constant)
        and isinstance(first.value.value, str)
    )
    if first is None or not is_docstring or first.end_lineno is None:
        return set()
    return set(range(first.lineno, first.end_lineno + 1))


def counted_lines(node: FunctionNode, source_lines: list[str]) -> int:
    skipped: set[int] = docstring_lines(node)
    end: int = node.end_lineno or node.lineno
    count: int = 0
    for number in range(node.lineno, end + 1):
        text: str = source_lines[number - 1].strip()
        if number not in skipped and text != "" and not text.startswith("#"):
            count += 1
    return count


def too_long_functions(path: Path) -> Iterator[str]:
    source: str = path.read_text(encoding="utf-8")
    source_lines: list[str] = source.splitlines()
    for node in ast.walk(ast.parse(source, filename=str(path))):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            lines: int = counted_lines(node, source_lines)
            if lines > MAX_LINES:
                yield f"{path}:{node.lineno}: {node.name} 가 {lines}줄이다 (최대 {MAX_LINES}줄)"


def python_files(roots: list[str]) -> Iterator[Path]:
    for root in roots:
        for path in sorted(Path(root).rglob("*.py")):
            if "migrations" not in path.parts:
                yield path


def main(roots: list[str]) -> int:
    problems: list[str] = [p for path in python_files(roots) for p in too_long_functions(path)]
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or list(DEFAULT_ROOTS)))
