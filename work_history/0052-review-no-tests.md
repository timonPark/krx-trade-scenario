# #52 리뷰 도구가 테스트를 돌리지 않게 하기

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/52 |
| 브랜치 | issue/52-review-no-tests |
| 이슈 카테고리 | DOCS |
| 시작 시간 | 2026-12-10 14:16 |
| 완료 시간 | 2026-12-10 14:25 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/53 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-10 14:18 | PR 확인 대기 | 2026-12-10 14:25 |

## 이력

### 2026-12-10 14:16 before 1~4. 이슈 식별자 받기 · 이슈 읽기 · 브랜치 생성 · 체크아웃

- 사용자가 #9 회고 제안의 적용분을 등록하고 먼저 진행하라고 했다. 라벨 DOCS, 마일스톤 없음, 부모 에픽 #51, 막는 이슈 없음, 댓글 없음.
- 원래 브랜치 main. main 최신에서 issue/52-review-no-tests 를 만들고 옮겼다.

### 2026-12-10 14:16 before 5. 이슈 기록 생성 · 진행 표시

기록을 만들고 #52 와 에픽 #51 을 In Progress 로 표시했다.

### 2026-12-10 14:16 before 6~9. 브레인스토밍 · 이슈 카테고리 확정 · 과거 기록 확인 · 플랜 작성

- 되짚기: 리뷰 도구가 같은 테스트 저장소로 동시에 테스트를 돌려 서로 깨뜨리지 않게, `code-review.md` 리뷰 지시 본보기의 "(테스트를 돌려 보는 것은 괜찮습니다)" 를 이슈의 문장으로 바꾼다.
- 어긋남·여쭐 것: 없음.
- 카테고리: DOCS (라벨과 같다).
- 과거 기록: `0042-review-type-rule.md` (같은 본보기의 한 줄 교체), `0009-ip-check.md` FEAT 3 (겪은 일).
- 플랜: 1. 그 괄호 문장 교체 → 확인: `git diff` 가 그 한 줄, `grep "테스트를 돌려 보는 것은 괜찮습니다"` 가 없음

### 2026-12-10 14:16 DOCS 1. 문서 작성

`docs/issue-workflow/code-review.md` 리뷰 지시 본보기 첫 문단의 괄호 문장을 이슈의 문장으로 바꿨다. `git diff` → 1 file changed, 1 insertion(+), 1 deletion(-). "테스트를 돌려 보는 것은 괜찮습니다" 0건.

### 2026-12-10 14:18 after 1. 테스트·검사 통과

- `uv run pytest` 212 passed, ruff·format·함수 길이 통과
- `npm test` 58 passed, lint 오류 없음, build 성공, check:api 같음

### 2026-12-10 14:18 after 2. 커밋 · 푸시 · PR

PR: https://github.com/timonPark/krx-trade-scenario/pull/53

### 2026-12-10 14:25 after 3. PR 확인

사용자가 추가 의견 없이 머지하라고 했다.

### 2026-12-10 14:25 after 4. 추가 작업 또는 머지

추가 의견 없음. `mergeable` 이 MERGEABLE 인 것을 확인한 뒤 PR #53 을 squash 머지했다 (상태 MERGED 확인).

### 2026-12-10 14:25 after 5. 회고

없음. 이슈가 바꿀 문장을 정해 두어 한 줄 교체로 끝났다.

### 2026-12-10 14:25 after 6. 최종 기록

결과: 리뷰 지시 본보기가 리뷰 도구에게 테스트와 검사를 돌리지 말라고 한다. PR #53 머지. 에픽 #51 의 마지막 하위 이슈다.
