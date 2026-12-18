# #148 거절 이유 코드를 한 모양으로

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/148 |
| 브랜치 | issue/148-refusal-reasons |
| 이슈 카테고리 | REFACTOR |
| 시작 시간 | 2026-12-18 10:35 |
| 완료 시간 | 2026-12-18 12:12 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/153 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-18 11:22 | after 3. PR 확인 대기 | 2026-12-18 12:12 |

## 이력

### 2026-12-18 10:35 before 1~9. 이슈 읽기 · 브랜치 · 기록 · 진행 표시 · 브레인스토밍 · 카테고리 · 과거 기록 · 플랜

구조 점검(2026-12-18) 1번 후보, 에픽 #146. 사용자가 고르고 "등록하고 바로 진행"을 지시했다. 모양은 구현 쪽이 정했다. 서브에이전트가 따로 작업 폴더에서 진행했다.
플랜: 1. outbound 의 ServiceRefused 하나로 → 2. 응답 reason 을 Literal 로, gen:api → 3. 화면 문구 표를 reasons.ts 하나로 → 확인: 테스트 앞뒤 통과, 옛 문구 표의 모든 항목이 같은 문구로 나온다.

### 2026-12-18 11:22 REFACTOR 1. 리팩터링

ServiceRefused(service, reason) 하나. TossRefused·TelegramRefused·DartRefused·NaverRefused 를 지웠다 (하위 클래스 없음: try 마다 한 서비스만 부른다). app 의 처리기는 ServiceRefused 하나에 건다 (unreachable 502, 그 밖 422 그대로). 응답의 reason 은 RefusalReason·MissingReason 값 목록. 화면 문구 표는 frontend/src/reasons.ts 의 REASON_MESSAGES 하나, 화면별로 다른 문구(toss invalid_key, 텔레그램 unreachable, 종목 invalid_request·ip_not_allowed)만 덮어쓴다. auth.ts 의 로그인 문구 표도 합쳤다. TRD 의 거절 설명을 고쳤다.
알릴 것: 화면이 같은 표를 쓰게 되어, 전에는 "서버 응답 N"으로 보이던 이유가 문구로 나올 수 있다(예: 로그인 화면에 toss_key_locked). 지금 화면에서 실제로 나오는 이유는 아니다.

### 2026-12-18 11:22 after 1~2. 테스트·검사 통과 · 커밋 · 푸시 · PR

조정자가 다시 돌림: pytest 666 passed (전 663, 새 테스트 3: 텔레그램 unreachable 502, 네이버 거절 422, OpenAPI 의 이유 값 목록), ruff·format·함수 길이, 화면 test 99·lint·build·check:api 통과. 옛 문구 표 여섯 파일의 모든 항목을 새 표·덮어쓰기와 스크립트로 견줘 다른 문구 0건.
PR https://github.com/timonPark/krx-trade-scenario/pull/153

### 2026-12-18 12:12 after 4. 머지

사용자가 머지를 지시했다. #148·#149 를 함께 머지한 main 에서 화면 test 99·lint·build·check:api 통과.

### 2026-12-18 12:12 after 5. 회고

없음. (테스트 DB 를 동시에 쓴 일은 #147 회고에 적었다.)

### 2026-12-18 12:12 after 6. 최종 기록

결과: 머지했다.
