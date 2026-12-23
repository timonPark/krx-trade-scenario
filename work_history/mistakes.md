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

## 6. PR 이 충돌하는지 계산 중인 것을 보고도 말하지 않고 머지를 여쭀다

- 상황: after 3 에서 PR 주소를 알리며 머지 여부를 여쭙던 때. 열한 이슈가 같은 문서를 동시에 고치고 있었다
- 한 일: `mergeable` 이 `UNKNOWN` 인 출력을 보고도 다시 보지 않았고, 확인하지 못했다고 말하지도 않았다. 사용자가 충돌을 물은 뒤에 `CONFLICTING` 인 것을 찾았다
- 했어야 하는 일: `MERGEABLE` 이 나올 때까지 다시 보고, 충돌이면 푼 뒤에 PR 확인을 받는다
- 출처: 0191-plan-measure-explore.md after 4. 추가 작업 또는 머지
- 막는 규칙: 없음 (after 4단계의 머지 직전에만 `mergeable` 을 본다)

## 7. before 의 여러 단계를 이력 한 항목으로 묶었다 (5의 되풀이)

- 상황: before 1~5 와 before 7~9 의 이력을 적던 때
- 한 일: 단계마다 나누지 않고 "before 1~5", "before 7~9" 두 항목으로 적었다
- 했어야 하는 일: 단계마다 항목을 하나씩 덧붙인다
- 출처: 0191-plan-measure-explore.md before 1~5, before 7~9
- 막는 규칙: work_history/README.md 의 "단계마다 하나씩 남긴다", 묶은 제목을 거절하는 `scripts/work_history.py append` (둘 다 이 이력을 적은 뒤에 들어왔다)

## 8. 파일 패턴을 따옴표로 감싸지 않아 zsh 가 명령을 멈췄다 (2의 되풀이)

- 상황: before 2~3 에서 먼저 한 작업 폴더를 찾던 때, CHORE 1 에서 시험 파일을 지우던 때 (두 번)
- 한 일: `ls -d ../krx-trade-scenario-195*`, `rm -rf ... neg*.txt` 를 그대로 돌려 "no matches found" 가 났다
- 했어야 하는 일: 맞는 파일이 없을 수 있는 패턴은 따옴표로 감싸 `find` 나 `git ls-files` 에 넘긴다
- 출처: 0195-command-allowlist.md after 5. 회고
- 막는 규칙: docs/issue-workflow/README.md 의 "셸" (명령이 읽을 파일 패턴은 따옴표로 감싼다)

## 9. 찾은 결과를 보기 전에 "없다"고 기록했다

- 상황: after 1 에서 바뀐 문서를 읽는 테스트를 찾던 때
- 한 일: 찾는 명령과 이력 쓰기를 한 번에 돌리며 "바뀐 문서를 읽는 테스트는 없다"고 미리 적었다. 결과에는 하나가 나왔다
- 했어야 하는 일: 찾은 결과를 읽은 뒤에 이력을 적는다
- 출처: 0195-command-allowlist.md after 2. 커밋 · 푸시 · PR
- 막는 규칙: CLAUDE.md 의 "근거" (무엇을 보고 한 말인지 적는다)

## 10. 이미 끝난 이슈와 대부분 겹치는 것을 알고도 분명히 알리지 않았다

- 상황: before 6 에서 #101 의 기록을 읽고, 물음의 답이 거의 나와 있는 것을 본 때
- 한 일: 겹친다고 알리지 않고 저녁까지 관찰을 돌리며 맥을 켜 두어 달라고 했다. 사용자가 지난번에 한 이슈가 아니냐고 물은 뒤에 말했다
- 했어야 하는 일: 이미 끝난 것과 새로 남은 것을 첫 보고에서 나눠 말하고, 바로 마칠지 함께 권한다
- 출처: 0163-naver-intraday-flow.md RESEARCH 1. 조사
- 막는 규칙: docs/issue-workflow/brainstorming.md 의 "순서" 3번 (더 단순한 길을 적는다), CLAUDE.md 의 "쓰기 전에 생각한다" (더 단순한 방법이 보이면 진행하기 전에 말한다)

## 11. 파일 패턴을 따옴표로 감싸지 않아 zsh 가 명령을 멈췄다 (2, 8의 되풀이)

- 상황: 네이버를 다루는 문서와 결정 기록을 찾던 때
- 한 일: `grep --include=*.md`, `docs/adr/*` 를 그대로 돌려 "no matches found" 가 났다
- 했어야 하는 일: 패턴을 따옴표로 감싼다
- 출처: 0163-naver-intraday-flow.md after 5. 회고
- 막는 규칙: docs/issue-workflow/README.md 의 "셸" (명령이 읽을 파일 패턴은 따옴표로 감싼다)

## 12. before 단계의 이력을 문서를 고친 뒤에 한꺼번에 적었다 (5의 되풀이)

- 상황: before 1~9 를 처리하던 때
- 한 일: 기록 파일은 먼저 만들었지만, 문서를 고친 뒤 같은 명령에서 before 아홉 단계와 DOCS 1 의 이력을 이어서 적었다
- 했어야 하는 일: 단계가 끝날 때마다 이력을 적고 다음 단계로 간다
- 출처: 0223-closed-overlap.md after 5. 회고
- 막는 규칙: docs/issue-workflow/README.md 의 "전체에 걸리는 규칙" (단계가 끝날 때마다 덧붙인 뒤 다음 단계로 간다)
