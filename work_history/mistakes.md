# 실수 노트

## 1. 명령을 변수에 담아 불러 zsh 가 낱말로 나누지 않았다

- 상황: before 6~9 의 이력 네 개를 한 번에 덧붙이던 때
- 한 일: `H="python3 scripts/work_history.py append 184"` 로 담고 `$H "<제목>"` 으로 불러 네 번 모두 "no such file or directory" 로 실패했다
- 했어야 하는 일: 되풀이할 명령은 함수로 만들어 부르거나 `bash -c` 로 돌린다
- 출처: 0184-retro-mistakes.md DOCS 1. 문서 작성
- 막는 규칙: docs/issue-workflow/README.md 의 "셸" (따옴표 없는 변수를 낱말로 나누기에 기대는 코드는 `bash -c` 로 돌린다)

## 2. 파일 패턴을 따옴표로 감싸지 않아 zsh 가 명령을 멈췄다

- 상황: before 에서 워크플로우 문서와 폴더 목록을 함께 읽던 때, after 5 에서 결정 기록이 있는지 찾던 때 (두 번)
- 한 일: `ls docs/issue-workflow/*/`, `ls docs/decisions*` 를 그대로 돌려 "no matches found" 로 멈췄다
- 했어야 하는 일: 맞는 파일이 없을 수 있는 패턴은 따옴표로 감싸 `find` 나 `git ls-files` 에 넘긴다
- 출처: 0185-history-new.md after 5. 회고
- 막는 규칙: docs/issue-workflow/README.md 의 "셸" (명령이 읽을 파일 패턴은 따옴표로 감싼다)
