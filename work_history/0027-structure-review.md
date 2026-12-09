# #27 세 번째 프로세스 '구조 점검' 정의와 /structure 명령

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/27 |
| 브랜치 | issue/27-structure-review |
| 이슈 카테고리 | DOCS |
| 시작 시간 | 2026-12-09 18:03 |
| 완료 시간 | 2026-12-09 18:09 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/36 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-09 18:08 | after 3. PR 확인 대기 (사용자가 PR 을 확인하고 의견을 주기를 기다림. 새 대화에서 /structure 를 불러 보는 것 포함) | 2026-12-09 18:09 |

## 이력

### 2026-12-09 18:03 before 1. 이슈 식별자 받기

사용자와 정한 순서(#23 → #24 → #27 → #25)의 다음. 27번.

### 2026-12-09 18:03 before 2. 이슈 읽기

`gh issue view 27 --json title,body,labels,milestone,blockedBy,comments`. 라벨 `DOCS`, 마일스톤 없음, 부모 에픽 #21, 막는 이슈 없음, 댓글 없음. 무엇을, 언제, 결과가 어디로 가는지는 사용자와 대화로 정한 것(2026-12-08)이 본문에 있다.

### 2026-12-09 18:03 before 3. 브랜치 생성

작업 폴더가 깨끗했다. 원래 브랜치는 `main`. `main` 의 최신에서 `issue/27-structure-review` 를 만들었다.

### 2026-12-09 18:03 before 4. 체크아웃

`git branch --show-current` → `issue/27-structure-review`

### 2026-12-09 18:03 before 5. 이슈 기록 생성 · 진행 표시

이 파일을 만들었다. `scripts/project-status.sh 27 in-progress` → "#27 → In Progress". 에픽 #21 은 이미 In Progress.

### 2026-12-09 18:06 before 6. 브레인스토밍

읽은 것: `CLAUDE.md` 의 이슈 처리·등록 절, `docs/issue-workflow/README.md` 의 마일스톤 절과 after 7, `README.md` 의 "일하는 방식"(mermaid 그림 둘), `.claude/skills/issue`, `issue-new` 의 SKILL.md 모양, `codebase-design` 스킬의 깊은 모듈 어휘(사용자 설정의 스킬이라 저장소 문서에는 필요한 말만 한국어로 옮긴다).

되짚기: 코드 리뷰는 한 이슈, 회고는 환경을 본다. 여러 이슈가 쌓인 코드 전체에서 깊게 만들 곳을 찾는 절차가 없다. 사용자와 정한 대로 문서와 `/structure` 명령을 만든다.

구현 쪽이 정한 것 (이슈에 없던 것):
- 후보를 찾는 기준 다섯(쓰는 쪽에 퍼진 순서, 지나가기만 하는 모듈, 흩어진 변경, 겉을 넘는 테스트, 문서의 경계와 어긋남)과 "후보가 아닌 것"(쓰는 곳이 하나인 추상화, 뒤 단계의 확장 지점, 검사기가 잡는 것, 열린 이슈). CLAUDE.md 의 "추상화는 쓰는 곳이 둘일 때"와 어긋나지 않게 했다.
- 추천 강도의 뜻: 강함 = 근거 두 곳 이상, 살펴볼 만함 = 근거 하나 또는 작은 이득, 추측 = 지금 근거 없이 문서가 보이는 앞일.
- 등록한 `REFACTOR` 이슈를 다음 마일스톤 이슈의 막는 이슈로 걸지 않고, 다음 이슈를 추천할 때 먼저 추천한다. 막는 관계로 걸면 다음 마일스톤의 모든 이슈에 걸어야 해 번거롭다.
- 구조 점검은 `work_history` 기록을 만들지 않는다. 남는 것은 보고서와 등록된 이슈다.
- 스킬은 `disable-model-invocation: true` (기존 두 스킬과 같다. 사용자가 부르는 명령이다).

- 만들 것: `structure-review.md`, `.claude/skills/structure/SKILL.md`, CLAUDE.md 의 "구조 점검" 절, 워크플로우 README 의 마일스톤 절 한 줄과 after 7 한 마디, README.md 의 "구조 점검" 절과 그림
- 만들지 않을 것: 후보 고치기, `docs/diagrams/*.html` (이슈가 말한 "그림"은 README.md 의 mermaid 로 본다)
- 완료 기준: 이슈의 네 기준 그대로. "`/structure` 를 불러 본다"는 이 대화에서 새 스킬이 등록되지 않으므로, 새 서브에이전트가 문서만 보고 1~4단계를 수행해 보고서를 내는 것으로 확인하고, 명령 자체는 PR 확인 때 사용자가 부른다.
- 이슈 카테고리: `DOCS`.

### 2026-12-09 18:06 before 7. 이슈 카테고리 확정

`DOCS` (이슈에 붙은 것과 같다).

### 2026-12-09 18:06 before 8. 과거 기록 확인

`0022-workflow-docs.md`, `0032-workflow-docs.md`: 워크플로우 문서를 고친 기록. 같은 말을 여러 문서에 둘 때 한 문장을 그대로 옮겼다. 이번에도 "언제 돌리는가"를 한 문장으로 세 곳에 둔다.

### 2026-12-09 18:06 before 9. 플랜 작성

1. `structure-review.md` → 확인: 순서, 기준, 보고서 양식, 등록으로 넘기는 법이 있다
2. SKILL.md → 확인: 기존 스킬과 같은 모양
3. CLAUDE.md, 워크플로우 README, README.md → 확인: "언제 돌리는가" 문장이 세 곳에서 같다 (`grep`)
4. 새 서브에이전트가 문서대로 1~4단계 → 확인: 보고서가 나오고, 모호했던 곳을 반영한다

### 2026-12-09 18:05 DOCS 1. 문서 작성 (진행 중)

1~3 을 썼다. TRD 3장의 이름이 "구성 요소"라 문서의 "패키지 구조"를 고쳤다. "언제 돌리는가" 문장은 CLAUDE.md 81줄, 워크플로우 README 60줄, structure-review.md, README.md 에 같은 말로 있다. 4 는 새 서브에이전트에게 맡겼다.

### 2026-12-09 18:08 DOCS 1. 문서 작성 (마침)

새 서브에이전트에게 `structure-review.md` 만 주고 1~4단계를 시켰다(약 2분). 문서만으로 보고서가 나왔다. 후보 다섯 (이 확인에서는 고르거나 등록하지 않는다, 첫 정식 점검은 M1 을 마칠 때):

1. 설정을 바꾸는 테스트가 `get_settings`·`get_engine` 캐시를 직접 비운다 (다섯 파일 일곱 곳, 비우는 방법도 제각각) — 강함
2. 테스트의 요청 도구(`TestClient(create_app(), client=...)`)와 로그인 도우미가 여러 벌 — 살펴볼 만함
3. `verify_account_password` 만 저장소 연결을 스스로 연다 (그래서 #6 테스트가 시험 전용 경로를 만들었다. #8 이 두 번째 쓰는 곳) — 살펴볼 만함
4. 세션 쿠키 속성이 붙이는 곳과 지우는 곳 두 곳에 — 살펴볼 만함
5. 정지 계정 거르기를 `login` 과 `require_account` 가 각자 한다 — 살펴볼 만함

서브에이전트가 문서만 보고 추측해야 했던 곳 아홉을 모두 문서에 반영했다:
- 뺀 후보를 적을 자리 → 보고서 양식에 "뺀 것"
- 세로 자르기·`gen:api` 의 동시 변경 → 기준 3 에서 세지 않는다
- 열린 이슈와 일부만 겹침 → 후보로 남기고 겹치는 것과 아닌 것을 적는다
- 강함과 살펴볼 만함의 경계 → 파일 수(셋 이상 / 둘)와 "열린 이슈나 다음 마일스톤이 같은 모양을 또 쓴다", 두 강도에 걸리면 높은 쪽
- 테스트끼리의 중복 → 테스트도 쓰는 쪽이다 (기준 1)
- 한 파일 안의 중복 → 코드 리뷰의 몫 (후보 아님)
- 모을 모듈이 없을 때의 삭제 시험 → 모았을 때 쓰는 쪽에서 사라지는 것을 적는다
- git log 범위와 제목 괄호 → 직전 구조 점검 이후(첫 점검은 전체), 마일스톤 이름 또는 `/structure`
- 만들어 낸 파일 → `api-types.gen.ts` 는 읽지 않는다

바뀐 기준으로 보면 후보 3 은 "#8 이 같은 모양을 또 쓴다"로 강함, 후보 4 는 한 파일 안의 중복이라 후보가 아니다. 이 판정은 M1 을 마칠 때의 정식 점검에서 다시 한다.

### 2026-12-09 18:08 after 1. 테스트·검사 통과

backend: `uv run pytest` → 90 passed / `ruff check` → All checks passed / `ruff format --check` → 36 files already formatted / `check_function_length.py` → 통과. frontend: `npm test` → 21 passed / `npm run lint` 통과 / `npm run build` → built / `npm run check:api` → 백엔드와 같다.

### 2026-12-09 18:08 after 2. 커밋 · 푸시 · PR

커밋 `213b882` 를 푸시하고 PR https://github.com/timonPark/krx-trade-scenario/pull/36 를 만들었다.

### 2026-12-09 18:08 after 3. PR 확인

PR 주소를 사용자에게 알리고 멈췄다. `/structure` 명령은 새 대화에서 불러 봐 달라고 했다.

### 2026-12-09 18:09 after 4. 추가 작업 또는 머지

사용자가 "네 머지해주세요"라고 했다. 추가 의견 없음. `/structure` 를 새 대화에서 불러 봤는지는 듣지 못했다(확인하지 못한 채로 머지). squash 머지한다.

### 2026-12-09 18:09 after 5. 회고

1. 워크플로우: 푸시 바로 뒤의 머지가 "Base branch was modified" 로 실패한다
   - 겪은 일: after 4 에서 재개 기록을 푸시하자마자 `gh pr merge 36 --squash` 가 "GraphQL: Base branch was modified" 로 실패했고, 3초 뒤 같은 명령으로 머지됐다. #32 의 after 4 에서도 똑같이 겪었다 (`0032-workflow-docs.md` 회고에서는 한 번뿐이라 제안하지 않았다). 두 번 모두 푸시 직후였다.
   - 고칠 곳: `docs/issue-workflow/README.md` after 4 의 "하는 일"에 "머지가 `Base branch was modified` 로 실패하면 몇 초 뒤 같은 명령을 한 번 다시 돌린다"를 더한다.

### 2026-12-09 18:09 after 6. 최종 기록

결과: 세 번째 프로세스 "구조 점검"(`docs/issue-workflow/structure-review.md`, `/structure`)을 만들고 CLAUDE.md, 워크플로우 README, README.md 에 같은 문장으로 넣었다. 새 서브에이전트의 시험 수행에서 나온 모호한 곳 아홉을 반영했다. PR #36 squash 머지(`0c59495`). 확인하지 못한 것: `/structure` 명령을 새 대화에서 부르는 것.
