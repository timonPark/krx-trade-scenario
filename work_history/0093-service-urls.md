# #93 바깥 서비스 목록을 설정 한 곳에서만 고치게

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/93 |
| 브랜치 | issue/93-service-urls |
| 이슈 카테고리 | REFACTOR |
| 시작 시간 | 2026-12-14 11:28 |
| 완료 시간 | 2026-12-14 11:42 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/96 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-14 11:36 | after 3. PR 확인 대기 | 2026-12-14 11:42 |

## 이력

### 2026-12-14 11:28 before 1~5. 이슈 읽기 · 브랜치 · 기록 · 진행 표시

이슈 #93 (마일스톤 없음, 라벨 REFACTOR, 에픽 #91). 막는 이슈 없음. 원래 브랜치 main. main 최신에서 issue/93-service-urls 를 만들었다. #93 을 in-progress 로 표시했다 (에픽 #91 은 이미 In Progress).

### 2026-12-14 11:28 before 6~9. 브레인스토밍 · 카테고리 · 과거 기록 · 플랜

- 되짚기: 테스트 준비(`isolate_settings`)가 서비스 주소 다섯을 손으로 닫힌 주소로 바꾸고, 바탕 주소 테스트도 네 이름을 손으로 적는다. 설정의 `REAL_SERVICE_URLS`·`BASE_URL_FIELDS` 를 돌게 바꿔, 서비스를 더할 때 설정만 고치면 되게 한다. 여쭐 것 없음.
- 정한 것: 바탕 주소 매개변수는 `sorted(BASE_URL_FIELDS)` (frozenset 차례가 실행마다 달라 테스트 이름이 바뀌지 않게). 새 테스트는 격리된 설정의 서비스 주소가 모두 실제 주소와 다름을 본다.
- 만들지 않을 것: 가짜 서버 fixture, 제품 코드.
- 카테고리: REFACTOR (이슈 라벨과 같음). 과거 기록: 0068-investor-flows.md (네이버 주소를 세 곳에 더함).
- 플랜: 1. 바꾸기 전 test_service_urls 통과 확인 2. 새 테스트를 쓴다 3. conftest 와 매개변수를 목록으로 → 확인: 통과, 루프를 빼면 새 테스트가 실패 4. 전체 검사

### 2026-12-14 11:28 REFACTOR 1. 리팩토링

- 바꾸기 전 test_service_urls 15 passed.
- `isolate_settings` 가 `REAL_SERVICE_URLS` 를 돌며 `KRX_<이름>` 을 닫힌 주소로 바꾼다. 서비스 이름을 따로 적지 않는다 (가짜 서버 fixture 의 이름은 범위 밖이라 그대로).
- 바탕 주소 테스트의 매개변수를 `sorted(BASE_URL_FIELDS)` 로.
- 새 테스트 `test_tests_never_point_at_a_real_service`: 서비스마다 격리된 설정의 주소가 실제 주소와 다르다. 루프가 마지막 서비스를 빠뜨리게 바꾸면 `[naver_base_url]` 이 FAILED (scratchpad 복사본으로 되돌리고 cmp 같음).
- test_service_urls 20 passed.

### 2026-12-14 11:31 REFACTOR 2. 테스트·검사 통과

백엔드 pytest 361 passed, ruff check·format, 함수 길이 통과. 화면 npm test 99 passed, lint, build, check:api 통과.

### 2026-12-14 11:33 REFACTOR 3. 코드 리뷰

| 도구 | 모델 | 걸린 시간 |
|---|---|---|
| Claude Code | Claude Opus 5.5 (새 서브에이전트) | 약 37초 |
| Codex | gpt-6-astra | 27초 |
| agy | Gemini 4 Neon (Medium) | 70초 |

agy 실행 앞뒤의 `git status` 가 같았다. Codex 는 GitHub 연결 실패로 이슈 원문을 읽지 못했다. Codex·agy 는 "지적 없음".

### 2026-12-14 11:33 REFACTOR 4. 리뷰 검증

| 지적한 도구 | 파일:줄 | 내용 | 판정 | 확인한 것 / 부적합 이유 |
|---|---|---|---|---|
| Claude | backend/tests/conftest.py:64-66 | `Settings` 에 주소 항목만 더하고 `REAL_SERVICE_URLS` 에 넣지 않으면 테스트가 그 주소를 닫지 못하고, 새 테스트도 못 잡는다 | 적합 | 설정 안에서 두 곳을 고쳐야 한다. 이슈의 목적("설정만 고치면 자동으로 막힌다")을 지키는 테스트가 필요하다 |
| Claude | backend/tests/test_service_urls.py:40-42 | `!=` 만 보면 실제 주소의 다른 표기나 다른 바깥 주소도 통과 | 적합 | 닫힌 주소는 `http://127.0.0.1:` 로 시작한다 |

### 2026-12-14 11:33 REFACTOR 5. 반영

- 새 테스트 `test_every_service_url_setting_is_in_the_service_list`: `Settings` 의 `_url` 항목(`database_url` 제외)이 `REAL_SERVICE_URLS` 의 키와 같고, `BASE_URL_FIELDS` 가 그 안에 든다.
- `test_tests_never_point_at_a_real_service` 는 주소가 `http://127.0.0.1:` 로 시작하는지 본다.

실패를 본 것 (scratchpad 복사 → 바꿈 → 돌림 → 되돌리고 cmp 같음):
- `REAL_SERVICE_URLS` 에서 naver 를 뺌 → `test_every_service_url_setting_is_in_the_service_list` FAILED (바탕 주소 테스트 `[naver_base_url]` 도 FAILED)
- 테스트 준비가 실제 주소에 `/` 를 붙여 넣게 바꿈 → `test_tests_never_point_at_a_real_service[telegram_base_url]` 등 FAILED

### 2026-12-14 11:35 after 1. 테스트·검사 통과

백엔드 pytest 362 passed, ruff check·format, 함수 길이 통과. 화면은 바뀌지 않았고 직전 실행에서 npm test 99 passed, lint, build, check:api 통과.

### 2026-12-14 11:36 after 2. 커밋 · 푸시 · PR

https://github.com/timonPark/krx-trade-scenario/pull/96

### 2026-12-14 11:42 after 3. PR 확인

사용자 확인: "네 머지하세요". 추가 의견 없음.

### 2026-12-14 11:42 after 4. 머지

PR #96 을 squash 로 머지했다.

### 2026-12-14 11:42 after 5. 회고

없음. 리뷰가 잡은 빈틈(설정 안의 두 목록)은 코드 리뷰 단계가 제 몫을 한 것이고, 되풀이를 막을 환경의 고칠 점은 찾지 못했다.

### 2026-12-14 11:42 after 6. 최종 기록

바깥 서비스를 더할 때 설정만 고치면 테스트에서도 막힌다. 사용자가 PR 을 확인했다.
