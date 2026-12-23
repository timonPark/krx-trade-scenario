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

## 3. 명령을 변수에 담아 불러 zsh 가 낱말로 나누지 않았다 (1의 되풀이)

- 상황: before 1~5 의 이력을 한 번에 덧붙이던 때
- 한 일: `H="python3 scripts/work_history.py"` 로 담고 `$H append ...` 로 불러 여섯 번 모두 "no such file or directory" 로 실패했다
- 했어야 하는 일: 되풀이할 명령은 함수로 만들어 부르거나 `bash -c` 로 돌린다
- 출처: 0213-single-doc-push.md before 5. 이슈 기록 생성 · 진행 표시
- 막는 규칙: docs/issue-workflow/README.md 의 "셸" (따옴표 없는 변수를 낱말로 나누기에 기대는 코드는 `bash -c` 로 돌린다)

## 4. 두 문서의 어긋남을 하나만 찾고 내용을 모두 맞췄다고 적었다

- 상황: #190 에서 #189 와의 충돌을 풀며 등록 문서와 결정 기록 문서를 견주던 때
- 한 일: 고치는 폴더만 맞추고 회고와 보고에 "내용은 맞췄다"고 했다. 200줄 확인과 테스트가 한쪽에 없는 것은 사용자가 제안을 검토하라고 한 뒤에 찾았다
- 했어야 하는 일: 같은 순서를 적은 두 문서는 단계마다 하나씩 견주고, 견준 범위를 말한다
- 출처: 0190-registration-rules.md after 5. 회고
- 막는 규칙: CLAUDE.md 의 "일부만 확인했을 때" (어디를 확인했고 어디를 하지 않았는지 말한다)

## 5. 이슈 기록을 문서를 다 고친 뒤에 만들고 before 아홉 단계를 한 항목으로 묶었다

- 상황: before 5단계. 규칙 문서를 고치는 작은 이슈라 바로 고치기 시작했다
- 한 일: 프로젝트 진행 표시만 하고, 기록 파일은 문서를 고친 뒤에 만들어 before 1~9 를 항목 하나로 적었다
- 했어야 하는 일: before 5단계에서 기록부터 만들고, 단계가 끝날 때마다 항목을 하나씩 덧붙인다
- 출처: 0182-check-means.md before 1~9
- 막는 규칙: docs/issue-workflow/README.md 의 "기록" (단계가 끝날 때마다 이력을 덧붙인 뒤 다음 단계로 간다)
