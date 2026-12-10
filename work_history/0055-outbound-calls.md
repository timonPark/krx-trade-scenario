# #55 바깥 서비스 호출과 실패 응답 한 곳으로 모으기

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/55 |
| 브랜치 | issue/55-outbound-calls |
| 이슈 카테고리 | REFACTOR |
| 시작 시간 | 2026-12-10 14:39 |
| 완료 시간 | 2026-12-10 14:55 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/58 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-10 14:51 | PR 확인 대기 | 2026-12-10 14:54 |

## 이력

### 2026-12-10 14:39 before 1~4. 이슈 식별자 받기 · 이슈 읽기 · 브랜치 생성 · 체크아웃

- 사용자가 #55 시작을 말했다. 라벨 REFACTOR, 마일스톤 없음, 부모 에픽 #54, 막는 이슈 없음, 댓글 없음. 이슈는 방금 등록한 것이라 본문은 등록 초안과 같다.
- 원래 브랜치 main. main 최신에서 issue/55-outbound-calls 를 만들고 옮겼다.

### 2026-12-10 14:39 before 5. 이슈 기록 생성 · 진행 표시

기록을 만들고 #55 와 에픽 #54 를 In Progress 로 표시했다.

### 2026-12-10 14:40 before 6~9. 브레인스토밍 · 이슈 카테고리 확정 · 과거 기록 확인 · 플랜 작성

- 되짚기: 바깥 호출(텔레그램, 토스, 공인 IP)의 요청 보내기·로그 끄기·시간 제한·닿지 못함 처리를 모듈 하나로, 주소 설정 검사기를 하나로, 실패→HTTP 응답 바꾸기를 앱 처리기로 모은다. API 의 요청·응답은 그대로.
- 어긋남·여쭐 것: 없음. 모양은 이슈의 "주고받는 것"이 정했다.
- 구현 결정 (내가 정함):
  - 모듈 이름 `krx_trade_scenario/outbound.py` (`config.py`, `db.py` 처럼 패키지 밖의 공용 모듈). 어느 기능 패키지(TRD 3장)에도 속하지 않는 공용 도구라서.
  - `Unreachable` 은 `except` 블록 밖에서 던진다. `raise ... from None` 은 `__cause__` 만 비우고 `__context__` 에는 원래 예외(주소 포함)가 남기 때문이다.
  - 검사기 하나에 세 설정을 걸고, 바탕 주소 둘만 끝의 `/` 를 뗀다 (필드 이름으로 가린다).
  - 토스 키 저장 경로의 비밀번호 확인도 `WrongPassword` 를 던져 처리기가 403 으로 바꾼다.
- 카테고리: REFACTOR (라벨과 같다).
- 과거 기록: `0007-telegram-alerts.md`, `0008-toss-key-account.md`, `0009-ip-check.md` (세 바깥 호출과 실패 응답을 만든 이슈. 로그 노출 테스트와 `from None` 결정).
- 플랜:
  1. 시작 전 전체 테스트 통과 확인 → 확인: `uv run pytest`
  2. `outbound.py` 와 그 테스트 (닿지 못함 → `Unreachable`, `__cause__`·`__context__` 없음) → 확인: `pytest tests/test_outbound.py`
  3. 텔레그램·토스·공인 IP 가 `call` 을 쓴다, 로그 끄기를 모듈로 옮긴다 → 확인: 기존 클라이언트·API 테스트 통과
  4. 설정 검사기 하나 → 확인: 새 설정 테스트
  5. 앱 처리기 다섯 개, API 경로의 except 제거, `TossKeyRejected`·`TossUnreachable` 제거와 TRD 7장 고침 → 확인: API 테스트 세 파일을 고치지 않고 통과, `Unreachable` 처리기 테스트
  6. 완료 기준의 grep → 확인: 출력을 기록에

### 2026-12-10 14:45 REFACTOR 1. 리팩토링

- 시작 전 `uv run pytest` 212 passed.
- `outbound.py`: `call`, `Unreachable`, 시간 제한 10초, 요청 로그 끄기. 새 테스트 `test_outbound.py` 3개 (상태와 관계없이 응답, `__cause__`·`__context__` 없음, 요청 로그 없음).
- 텔레그램·토스·공인 IP 가 `call` 을 쓴다. 각 모듈의 로그 끄기와 시간 제한 상수를 지웠다.
- `TossKeyRejected`·`TossUnreachable` 제거. `check_ip_allowed` 는 `TossRefused` 를 올려 보낸다. `test_toss_client.py` 의 두 테스트를 이유 검사로 바꿨다.
- 앱 처리기: `answer_failure` 하나가 `WrongPassword` 403, `TossKeyMissing` 409, `Unreachable` 502, `TelegramRefused`·`TossRefused` 422/502 를 바꾼다. API 경로의 except 와 `send_test_message`·`unlock_or_refuse`·`check_ip_or_refuse` 를 지웠다. 토스 저장 경로의 비밀번호 확인은 `WrongPassword` 를 던진다. 새 테스트 `test_failure_answers.py` (경로가 `Unreachable` 을 올려 보내면 502).
- 설정: 검사기 `read_service_url` 하나가 세 주소를 정리한다. 바탕 주소 둘만 끝의 `/` 를 뗀다. 새 테스트 `test_service_urls.py` 5개.
- TRD 7장에 "바깥 호출과 실패 응답" 결정과 `check_ip_allowed` 의 실패 약속을 적었다.
- 완료 기준 grep: httpx 직접 호출은 `outbound.py:33` 하나, 로그 끄기는 `outbound.py:16` 하나, API 경로에 해당 예외의 except 없음 (`access.py` 의 `ValueError` 는 IP 읽기), `TossKeyRejected`·`TossUnreachable` 0건, `test_connection.py`·`test_toss_connection.py`·`test_ip_check.py` 변경 없음.
- `check:api` 가 처음에 달랐다: IP 확인 경로의 새 docstring 이 OpenAPI 설명으로 나갔다. API 문서를 바꾸지 않으려고 주석으로 바꿨다.

### 2026-12-10 14:45 REFACTOR 2. 테스트·검사 통과

- `uv run pytest` 221 passed (212 + 새 9), ruff·format·함수 길이 통과
- `npm test` 58 passed, lint 오류 없음, build 성공, check:api 같음

### 2026-12-10 14:51 REFACTOR 3. 코드 리뷰

| 도구 | 모델 | 걸린 시간 |
|---|---|---|
| Claude Code | 새 서브에이전트 (general-purpose) | 약 95초 |
| Codex | gpt-6-astra | 49초 |
| agy | Gemini 4 Neon (Medium) | 162초 |

세 도구 모두 테스트를 돌리지 않았다 (#52 의 지시). agy 실행 앞뒤 `git status` 같음.

### 2026-12-10 14:51 REFACTOR 4. 리뷰 검증

| 지적한 도구 | 파일:줄 | 내용 | 판정 | 확인한 것 / 부적합 이유 |
|---|---|---|---|---|
| Codex | tests/test_outbound.py:18, test_toss_client.py:143,152 | `with pytest.raises(...) as` 변수에 타입 없음 | 부적합 | `pytest.raises` 가 타입이 정해진 ExceptionInfo 를 돌려준다. #8·#9 의 테스트와 같은 모양이고 그때 지적되지 않았다 |
| Claude | api/app.py:59,64 | `SERVICE_REFUSALS` 를 두고 isinstance 에 두 예외를 다시 씀 | 적합 | 목록이 둘로 갈라져 한쪽만 고치면 500 |
| Claude, agy | api/app.py:66 | `FIXED_FAILURES[type(error)]` 는 하위 클래스에서 KeyError | 적합 | Starlette 는 MRO 로 처리기를 고른다 |
| Claude | outbound.py:30-34 | `httpx.InvalidURL` 은 HTTPError 가 아니라 주소가 든 예외가 올라간다 | 적합 | `http://bad\x00host/...` 로 InvalidURL 을 확인함 |
| Claude, agy | tests/test_service_urls.py | 텔레그램 바탕 주소, 빈 문자열 `""`, 공인 IP 의 앞뒤 공백을 보지 않는다 | 적합 | |
| Claude | docs/TRD.md 3장 | 새 공용 모듈 `outbound.py` 가 구성 요소에 없다 | 적합 | M2 가 찾을 모듈 |
| agy | outbound.py:14-15 | 타입이 명시된 튜플의 반복문 변수를 따로 선언 | 적합 | 코드 규칙 3 의 단서 (#42) |
| agy | api/app.py:95-96 | 반복문 변수 `failure: type[Exception]` 따로 선언 | 적합 | 같은 이유 |

### 2026-12-10 14:51 REFACTOR 5. 반영

- `api/app.py`: `failure_answer` 가 `SERVICE_REFUSALS` 를 쓰고, 고정 실패는 isinstance 로 찾는다 (못 찾으면 다시 던진다). 반복문 변수 선언 제거.
- `outbound.py`: `httpx.InvalidURL` 도 `Unreachable` 로. 반복문 변수 선언 제거.
- TRD 3장에 `outbound.py` 한 줄.
- 더한 테스트와 일부러 깨뜨려 본 실패 (모두 되돌리고 `cmp` 로 같음 확인):
  - InvalidURL 잡기 제거 → `test_invalid_url_is_unreachable_without_the_url` 실패. 처음 쓴 주소(`http://[bad-host...`)는 ConnectError 라 깨뜨려도 통과했다. 제어 문자 주소로 바꿔 다시 확인.
  - isinstance 찾기를 정확한 타입 찾기로 → `test_subclass_of_a_failure_gets_the_same_answer` 실패
  - 바탕 주소에서 텔레그램 빼기 → `test_base_urls_..._slash[telegram_base_url]` 실패
  - 공백 빼기 제거 → `test_public_ip_url_keeps_its_trailing_slash` 실패. 처음에는 서식 정리 뒤 내 문자열 교체가 걸리지 않아 공백 없는 값으로 시험하고 있었고 깨뜨려도 통과했다. 고쳐서 다시 확인.
  - 빈 값 처리 바꾸기 → `test_blank_service_url_means_the_real_service` 의 `""`·`"  "` 경우 실패

### 2026-12-10 14:51 after 1. 테스트·검사 통과

- `uv run pytest` 227 passed, ruff·format·함수 길이 통과
- `npm test` 58 passed, lint 오류 없음, build 성공, check:api 같음

### 2026-12-10 14:51 after 2. 커밋 · 푸시 · PR

PR: https://github.com/timonPark/krx-trade-scenario/pull/58

### 2026-12-10 14:54 after 3. PR 확인

사용자가 눈으로 검증할 수 있는지 물었다. 동작이 바뀌지 않는 리팩터링이라 화면으로는 실패 문구가 같은지만 볼 수 있다고 답하고, 확인할 네 가지를 알렸다. 그 뒤 추가 의견 없이 머지하라고 했다.

### 2026-12-10 14:55 after 4. 추가 작업 또는 머지

추가 의견 없음. `mergeable` 이 MERGEABLE 인 것을 확인한 뒤 PR #58 을 squash 머지했다 (상태 MERGED 확인).

### 2026-12-10 14:55 after 5. 회고

없음. 겪은 문제 둘은 이미 있는 장치가 잡았다.
- 새 docstring 이 OpenAPI 설명으로 나간 것은 `check:api` 가 잡았다 (REFACTOR 1).
- 테스트 둘이 아무것도 지키지 못하던 것은 "반영"의 일부러 깨뜨려 보기가 잡았다 (REFACTOR 5). 원인은 내 일회용 문자열 교체가 서식 정리 뒤 걸리지 않은 것과 잘못 고른 시험 주소로, 환경이 아니라 내 실행의 실수다.

### 2026-12-10 14:55 after 6. 최종 기록

결과: 바깥 호출은 `outbound.call` 하나를, 실패 응답은 앱 처리기 하나를 지난다. API 와 화면의 동작은 그대로. PR #58 머지.
