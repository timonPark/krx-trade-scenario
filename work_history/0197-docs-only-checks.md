# #197 문서만 바뀐 이슈에서 돌릴 검사 정하기

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/197 |
| 브랜치 | issue/197-docs-only-checks |
| 이슈 카테고리 | DOCS |
| 시작 시간 | 2026-12-23 10:35 |
| 완료 시간 |  |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/198 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-23 10:38 | after 3. PR 확인 대기 | |

## 이력

### 2026-12-23 10:35 before 1~9. 이슈 읽기 · 브랜치 · 기록 · 진행 표시 · 브레인스토밍 · 카테고리 · 과거 기록 · 플랜

#180 회고 제안 중 적절한 것만 등록하고 진행하라는 사용자의 지시로 #179 아래에 등록했다. 막는 이슈 없음. 등록 전의 새 서브에이전트 점검("처음 보는 눈")은 이슈가 작아 하지 않았다. #188 이 원래 폴더 옆에서 처리되고 있어 별도 작업 폴더에서 한다.
찾은 것: `test_strategy_conditions.py` 가 `docs/TRD.md` 를 읽는다. 사용자에게 처음 제안한 "문서만 바뀌면 코드 검사를 돌리지 않는다"만으로는 이 테스트를 놓친다. 바뀐 문서를 읽는 테스트는 돌리게 했다.
구현 쪽이 정함: 문서의 범위(`.md`, `docs/`·`prototype/` 의 HTML), 읽는 테스트를 파일 이름으로 찾는 것(주석에만 이름이 나와도 돌린다. 더 돌리는 쪽이라 놓치지 않는다).
과거 기록: 0177(코드 검사를 돌리지 않음), 0180(전체를 돌림, 206초).
플랜: 1. 워크플로우 문서에 절을 더하고 `CLAUDE.md` 에 요약 한 줄 → 확인: 적은 명령을 실제로 돌려 결과를 본다.

### 2026-12-23 10:38 DOCS 1. 문서 작성

- `docs/issue-workflow/README.md`: after 1단계에서 새 절 "문서만 바뀐 이슈의 검사"를 가리킨다. PR 본문의 작동 증거에 돌리지 않은 사실을 적는다.
- `CLAUDE.md` "실행과 검사": 예외 한 줄.
- 적은 명령을 돌려 봤다: `TRD.md` → `test_strategy_conditions.py`, `CLAUDE.md`·`README.md` → 없음. `npm test -- vite-config.test.ts` 는 그 파일만 돌았다.

### 2026-12-23 10:38 after 1. 테스트·검사 통과

새 규칙이 머지되기 전이라 예전 규칙대로 전체를 돌렸다. pytest 는 저장소를 쓰는 13개 파일(224 passed, 152초)과 나머지(445 passed, 56초)로 나눠 동시에 돌렸다. 합 669 로 모은 테스트 수와 같다. ruff check·format, 함수 길이, 화면의 테스트·lint·build·check:api 통과. 화면과 그림은 바뀌지 않았다.

### 2026-12-23 10:38 after 2. 커밋 · 푸시 · PR

PR https://github.com/timonPark/krx-trade-scenario/pull/198
