# #92 종목 자료 테스트의 missing 필터 지우기

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/92 |
| 브랜치 | issue/92-missing-filters |
| 이슈 카테고리 | REFACTOR |
| 시작 시간 | 2026-12-14 10:48 |
| 완료 시간 | 2026-12-14 11:24 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/95 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-14 11:05 | after 3. PR 확인 대기 | 2026-12-14 11:24 |

## 이력

### 2026-12-14 10:48 before 1~5. 이슈 읽기 · 브랜치 · 기록 · 진행 표시

이슈 #92 (마일스톤 없음, 라벨 REFACTOR, 에픽 #91). 막는 이슈 없음. 원래 브랜치 main. main 최신에서 issue/92-missing-filters 를 만들었다. #92 와 에픽 #91 을 in-progress 로 표시했다.

### 2026-12-14 10:48 before 6~9. 브레인스토밍 · 카테고리 · 과거 기록 · 플랜

- 되짚기: 칸별 경로로 나뉜 뒤 쓸모없어진 `missing` 거르는 도우미 셋(`toss_missing`, `flow_missing`, `dart_missing`)을 지우고, `missing` 일부만 보던 단언(`in` 다섯 곳, 둘 중 하나 허용 한 곳: test_stock_data 203·336, test_stock_dart 97·147·154·235·270)을 전체 비교로 바꾼다. 여쭐 것 없음.
- 만들 것: 위 변경. 섞여 오는 항목이 드러나면 그 경로를 고친다. 만들지 않을 것: 제품 코드의 구조.
- 완료 기준: 이슈 그대로.
- 카테고리: REFACTOR (이슈 라벨과 같음).
- 과거 기록: 0068-investor-flows.md (도우미를 만들고 고친 곳).
- 플랜: 1. 바꾸기 전 네 테스트 파일 통과 확인 → 확인: pytest 2. 도우미를 지우고 `data["missing"]` 로 → 확인: 통과 3. 일부 단언을 `==` 로, 기대값은 그 경우에 실제로 오는 것을 코드로 따져 정한다 → 확인: 통과, 기대값마다 근거 4. 전체 검사

### 2026-12-14 10:52 REFACTOR 1. 리팩토링

- 바꾸기 전 종목 자료 테스트 네 파일 80 passed.
- 도우미 셋을 지우고 `data["missing"]` 를 그대로 견줬다 → 80 passed. 다른 칸 항목이 섞여 오는 경로는 드러나지 않았다.
- 일부만 보던 단언 여섯을 `==` 로 바꿨다. 기대값의 근거:
  - test_stock_data 203·336: `/price` 응답은 현재가 칸뿐이라 `[price]` 하나.
  - test_stock_dart 92: 보고서가 없으면 재무만 `no_report`, 공시는 받는다.
  - test_stock_dart 142·149·230: 키가 거절되거나(010) 제한(020)이거나 닿지 못하면 고유번호 목록부터 받지 못해 재무와 공시가 같은 이유로 빈다. 230 은 매개변수 `closed` 면 `dart_unreachable`, `fake` 면 `dart_key_refused` 로 갈라 정했다. 같은 모양이 셋이라 `both_dart_items(reason)` 도우미를 뒀다.
  - test_stock_dart 265: 값 모양이 틀리면 재무만 `dart_failed`, 공시는 받는다.
- 위 두 파일 53 passed.

### 2026-12-14 10:55 REFACTOR 2. 테스트·검사 통과

백엔드 pytest 356 passed, ruff check·format, 함수 길이 통과. 화면 npm test 99 passed, lint, build, check:api 통과.

### 2026-12-14 10:59 REFACTOR 3. 코드 리뷰

| 도구 | 모델 | 걸린 시간 |
|---|---|---|
| Claude Code | Claude Opus 5.5 (새 서브에이전트) | 약 45초 |
| Codex | gpt-6-astra | 42초 (두 번째 실행) |
| agy | Gemini 4 Neon (Medium) | 약 135초 |

Codex 첫 실행은 저장소 밖(scratchpad)에서 띄워 "Not inside a trusted directory" 로 바로 멈췄다. 저장소 루트에서 다시 돌렸다. Codex 는 GitHub 연결 실패로 이슈 원문을 읽지 못했다. agy 실행 앞뒤의 `git status` 가 같았다. Codex·agy 는 "지적 없음".

### 2026-12-14 10:59 REFACTOR 4. 리뷰 검증

| 지적한 도구 | 파일:줄 | 내용 | 판정 | 확인한 것 / 부적합 이유 |
|---|---|---|---|---|
| Claude | backend/tests/test_stock_dart.py:29 | `both_dart_items` 를 세 곳만 쓰고 같은 모양의 다른 세 테스트는 리터럴 | 적합 (도우미를 없애는 쪽으로) | 이 이슈가 건드리지 않은 세 테스트를 바꾸는 대신, 도우미를 지우고 이 이슈의 세 곳도 기존 테스트처럼 리터럴로 맞췄다 |
| Claude | backend/tests/test_stock_dart.py:29-31 | 도우미 이름과 독스트링이 하는 일을 다 드러내지 않음 | 적합 | 위에서 도우미를 지워 함께 풀렸다 |
| Claude | backend/tests/test_stock_dart.py:233 | 테스트 안에서 base_url 로 이유를 가름 | 적합 | `parametrize(("base_url", "reason"), ...)` 쌍으로 바꿔 분기를 없앴다 |

### 2026-12-14 10:59 REFACTOR 5. 반영

위 셋을 반영했다. 새로 더한 테스트는 없고 단언의 모양만 바뀌었다. test_stock_dart.py 26 passed.

### 2026-12-14 11:05 after 1. 테스트·검사 통과

리뷰 반영 뒤 함수 길이 검사가 test_a_refused_or_unreachable_key_is_in_no_response_or_log 22줄을 잡아, 기대값을 `DART_ITEMS` 로 한 줄로 만들었다. 그 뒤 백엔드 pytest 356 passed, ruff check·format, 함수 길이 통과. 화면은 바뀌지 않았고 직전 실행에서 npm test 99 passed, lint, build, check:api 통과.

### 2026-12-14 11:05 after 2. 커밋 · 푸시 · PR

https://github.com/timonPark/krx-trade-scenario/pull/95

### 2026-12-14 11:24 after 3. PR 확인

사용자 확인: "네 머지해주세요". 추가 의견 없음.

### 2026-12-14 11:24 after 4. 머지

PR #95 를 squash 로 머지했다.

### 2026-12-14 11:24 after 5. 회고

1. 도구: Codex 리뷰는 저장소 루트에서 실행한다고 code-review.md 에 적는다
   - 겪은 일: 결과 파일을 모으려고 scratchpad 로 cd 한 뒤 codex exec 를 띄워 "Not inside a trusted directory" 로 바로 멈췄다 (REFACTOR 3).
   - 고칠 곳: `docs/issue-workflow/code-review.md` 의 Codex 실행 줄에 "저장소 루트에서 실행한다(`-o` 의 결과 파일만 바깥 경로)"를 더한다.

### 2026-12-14 11:24 after 6. 최종 기록

종목 자료 테스트가 missing 을 거르지 않고 전체를 견준다. 사용자가 PR 을 확인했다.

### 2026-12-14 11:28 after 5. 회고 (바로잡음)

앞의 제안을 거둔다. 원인은 문서가 아니라 실행 위치를 틀린 실수였고, 문서 한 줄로는 막지 못한다. 제안 없음.
