# #188 이슈 순서를 그림으로 확인

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/188 |
| 브랜치 | issue/188-issue-graph |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-23 10:23 |
| 완료 시간 | 2026-12-23 10:42 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/199 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-23 10:41 | after 3. PR 확인 대기 | 2026-12-23 10:42 |

## 이력

### 2026-12-23 10:25 before 1~5. 이슈 식별자 받기 · 이슈 읽기 · 브랜치 생성 · 체크아웃 · 이슈 기록 생성 · 진행 표시

막는 이슈 없음, 마일스톤 없음, 라벨 FEAT. #180 이 다른 세션에서 동시에 처리되고 있어 별도 작업 폴더(../krx-trade-scenario-188-issue-graph)에서 origin/main(e4f4e8f)으로 브랜치를 만들었다. #188 과 에픽 #179 를 In Progress 로 표시했다.

### 2026-12-23 10:25 before 6. 브레인스토밍

만들 것
- `scripts/issue-graph.sh <에픽 번호> [출력 파일]` 과 테스트 `scripts/tests/issue-graph.test.sh`. 이슈에 적힌 동작 그대로.
- 등록 10단계, before 2단계, `/issue-new`, `CLAUDE.md` 요약, README 의 등록 절, 등록 그림과 처리 그림.

만들지 않을 것
- 세션을 띄우는 규칙(#181), 템플릿의 "그림 도구" 설정과 그 도구를 위한 JSON(이 저장소에는 쓰는 곳이 없다).

구현 쪽이 정한 것
- 시작 묶음은 표준 오류로 글로도 낸다. 묶음을 사용자에게 알려야 하는데 표준 출력은 경로 하나로 정해져 있다.
- 종료 코드 1 은 순환에만 쓴다. GitHub 에서 읽지 못한 것, 파일을 쓰지 못한 것도 2 다.
- 이슈마다 `gh issue view` 를 부르는 대신 GraphQL 한 번으로 읽는다. 실제로 #179 로 불러 응답 모양을 확인했다.
- 한 열을 건너뛰는 화살표는 상자 위의 빈 길로 지나게 한다. 템플릿은 상자 밑으로 휘어, 상자 높이가 달라지면 겹친다.
- 색과 카드는 앱 화면(`frontend/src/index.css`)의 값을 쓴다.
- jq 프로그램은 `scripts/issue-graph/` 에 모델, 배치, 화면 셋으로 나눈다.

완료 기준: 이슈의 다섯 줄 그대로.
이슈 카테고리: FEAT. 새 명령이 생긴다. 붙어 있던 라벨과 같다.

### 2026-12-23 10:25 before 7~9. 이슈 카테고리 확정 · 과거 기록 확인 · 플랜 작성

과거 기록: #22(등록·처리 그림과 문서), #142·#177(결과물을 직접 열어 보기), #143(보고서의 완료 기준).

1. 가짜 gh 로 테스트를 먼저 쓴다 → 확인: 스크립트가 없어 실패한다
2. 스크립트 → 확인: 테스트 통과, #179 의 관계와 같은 그림
3. 그림 캡처(#179, 순환·밖·닫힘을 섞은 예, 좁은 화면) → 확인: 잘림·겹침 없음
4. 문서, 명령, 그림 → 확인: 완료 기준을 문서에서 찾는다
5. 전체 검사, 코드 리뷰 셋, 반영 → 확인: 모두 통과

### 2026-12-23 10:31 FEAT 1. TDD

테스트를 먼저 써서 31건이 실패하는 것을 본 뒤 `scripts/issue-graph.sh` 와 `scripts/issue-graph/`(model, layout, page)를 썼다. `bash scripts/tests/issue-graph.test.sh` → 통과 32.
#179 로 돌린 묶음과 화살표가 이슈마다 `gh issue view` 로 읽은 막는 관계(#181←#180, #193←#184, #195←#180·#181·#188·#190·#191)와 같다.
캡처를 보고 고친 것: #184→#193 선이 #195 로 가는 세로선과 만나 합쳐지는지 구분되지 않아, 열을 건너뛰는 화살표를 상자의 더 아래쪽에서 나가게 했다.
문서: 등록 10단계와 "순서 확인" 절, before 2단계, CLAUDE.md, README.md, /issue-new, 등록 그림과 처리 그림.

### 2026-12-23 10:31 FEAT 2. 테스트·검사 통과

pytest 669 passed, ruff·format·함수 길이 통과, 프론트 테스트 99 passed, lint·build·check:api 통과, issue-graph.test.sh 통과 32.

### 2026-12-23 10:37 FEAT 3. 코드 리뷰

| 도구 | 모델 | 걸린 시간 |
|---|---|---|
| Claude Code | 이 세션과 같은 모델 (새 서브에이전트) | 1분 39초 |
| Codex | gpt-6-astra | 36초. 네트워크가 막혀 이슈 본문은 읽지 못하고 코드와 문서만 봤다 |
| agy | Gemini Neon (Medium) | 4분 24초 |

### 2026-12-23 10:37 FEAT 4. 리뷰 검증

| 지적한 도구 | 파일:줄 | 내용 | 판정 | 확인한 것 / 부적합 이유 |
|---|---|---|---|---|
| Claude Code | scripts/issue-graph.sh:18 | 에픽 자신이 막혀 있어도 하위 이슈가 "지금 시작할 이슈"로 나온다 | 적합 | #13 이 열린 #12 에 막혀 있는 것을 GitHub 에서 봤고, 테스트를 더해 실패를 봤다 |
| Claude Code, Codex | docs/issue-workflow/README.md:71 | 열린 하위 이슈가 하나일 때 막혔는지 보지 않는다 | 적합 | 문장에 없었다 |
| Claude Code, Codex | docs/issue-workflow/registration.md, model.jq:31 | M7 의 시작 조건이 순서 확인에 없다 | 적합 | 그림은 막는 관계만 본다. 문서에 따로 보라고 적는다 |
| Claude Code | scripts/tests/issue-graph.test.sh:17 | 가짜 gh 가 쿼리를 보지 않는다 | 적합 | first: 50 을 5 로 줄인 복사본에서 이제 36건이 실패한다 |
| Claude Code | model.jq:20 | 에픽 밖을 거치는 순환을 찾지 못한다 | 적합 | "밖을 기다림"으로 나와 시작할 수 있다고 잘못 알리지는 않는다. 한계를 스크립트 머리말에 적는다 |
| Claude Code | docs/diagrams/issue-registration.html | 도구 업데이트 알림이 들어갔다 | 적합 | 캡처에 보였다 |
| Claude Code | scripts/tests/issue-graph.test.sh | 번호가 같은 다른 저장소, 화살표 길의 테스트가 없다 | 적합 | 복사본에서 구현을 바꾸면 실패한다 (1건, 2건) |
| agy | CLAUDE.md:77 | 등록과 시작의 조건 차이(열린 하위 이슈)가 요약에 없다 | 적합 | 자세한 문서와 달랐다 |
| agy | page.jq:37 | 순환만 있을 때의 문구 테스트가 없다 | 적합 | 문구를 바꾼 복사본에서 1건 실패한다 |
| agy | layout.jq:61 | 왼쪽으로 가는 화살표의 테스트가 없다 | 적합 | 길을 바꾼 복사본에서 실패한다 |

### 2026-12-23 10:37 FEAT 5. 반영

적합한 10건을 모두 반영했다. `bash scripts/tests/issue-graph.test.sh` → 통과 41. 에픽이 막혔으면 맨 위에 "아직 시작할 수 없다"를 보이고 순서는 그대로 그린다(구현 쪽이 정함). 막힌 에픽의 예와 등록 그림을 다시 캡처해 확인했다.

### 2026-12-23 10:40 after 1. 테스트·검사 통과

먼저 머지된 #180 을 `git merge origin/main` 으로 합쳤다. `docs/issue-workflow/README.md` 의 "전체에 걸리는 규칙"에서 충돌했고, #180 이 고친 줄과 이 이슈가 더한 "에픽 번호를 받았을 때" 줄을 모두 남겼다.
합친 뒤: pytest 669 passed (저장소를 쓰는 13개 파일 224, 쓰지 않는 30개 파일 445 로 나눠 동시에), ruff·format·함수 길이 통과, 프론트 99 passed, lint·build·check:api 통과, issue-graph.test.sh 통과 41.
캡처: captures/188-epic179.png, 188-mixed.png(순환·밖·닫힘), 188-blocked-epic.png, 188-narrow.png, 188-issue-registration.png. #179 그림을 브라우저로 열어 페이지 오류 0건.

### 2026-12-23 10:41 after 2. 커밋 · 푸시 · PR

PR https://github.com/timonPark/krx-trade-scenario/pull/199. 푸시 전에 #197(문서만 바뀜)도 충돌 없이 합쳤다.

### 2026-12-23 10:42 after 3~4. PR 확인 · 머지

사용자가 대화에서 머지를 승인했다. 추가 의견 없음.

### 2026-12-23 10:42 after 5. 회고

1. 정보: 리뷰를 맡기기 전에 이슈 본문을 파일로 저장해 두고, 리뷰 지시에 그 경로를 적는다.
   - 겪은 일: Codex 는 읽기 전용 샌드박스에 네트워크가 없어 `gh issue view` 가 실패했고, 완료 기준을 채웠는지 판단하지 못했다 (FEAT 3 이력).
   - 고칠 곳: docs/issue-workflow/code-review.md 의 리뷰 지시 본보기. "이슈 본문은 `gh issue view` 로" 를 저장한 파일 경로로 바꾼다.
2. 워크플로우: 머지 충돌을 푼 뒤 `git diff origin/main` 으로, 내가 고치지 않은 줄이 남거나 사라지지 않았는지 본다.
   - 겪은 일: 두 변경을 모두 남기려고 충돌 표시만 지웠더니 #180 이 고친 "멈출 때", "이어서 하기"의 옛 문장이 함께 남아 같은 항목이 두 번 나왔다. 전체 검사는 이것을 잡지 못한다 (after 1 이력의 병합).
   - 고칠 곳: docs/issue-workflow/README.md 의 "머지 충돌" 2번에 한 문장을 더한다.
3. 도구: 백엔드 테스트를 저장소를 쓰는 파일과 쓰지 않는 파일로 나눠 동시에 돌리는 명령을 만든다.
   - 겪은 일: 한 번에 돌리면 3분 27초, 나눠 돌리면 2분 37초였다. 나누는 목록을 그때그때 만들었다 (after 1 이력).
   - 고칠 곳: backend/README.md 와 CLAUDE.md 의 "실행과 검사".

### 2026-12-23 10:42 after 6. 최종 기록

결과: `scripts/issue-graph.sh <에픽 번호>` 가 하위 이슈의 앞뒤 관계와 지금 시작할 이슈를 그리고, 등록을 마칠 때와 에픽 번호로 시작할 때 이 그림으로 순서를 확인받는다. PR #199 머지.
