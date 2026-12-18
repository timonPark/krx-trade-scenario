# #147 테스트의 계정 준비와 비밀 검사를 한 곳에

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/147 |
| 브랜치 | issue/147-test-setup |
| 이슈 카테고리 | REFACTOR |
| 시작 시간 | 2026-12-18 10:35 |
| 완료 시간 | 2026-12-18 12:10 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/152 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-18 11:22 | after 3. PR 확인 대기 | 2026-12-18 12:10 |

## 이력

### 2026-12-18 10:35 before 1~9. 이슈 읽기 · 브랜치 · 기록 · 진행 표시 · 브레인스토밍 · 카테고리 · 과거 기록 · 플랜

구조 점검(2026-12-18) 5·6번 후보, 에픽 #146. 사용자가 고르고 "등록하고 바로 진행"을 지시했다. 모양은 구현 쪽이 정했다. 서브에이전트가 따로 작업 폴더에서 #148·#149 와 같이 진행했다.
플랜: 1. 두 번째 계정·토스 연결 준비, 로그인 도우미, 비밀 검사를 conftest 로 → 확인: 테스트 수 앞뒤 같고 통과.

### 2026-12-18 11:22 REFACTOR 1. 리팩터링

conftest: MINA_* 상수, toss_connected(login_id, password, client_id, secret, account_ref) 가 가짜 토스에 키를 등록하고 저장, save_toss_key 에 client_id, log_in(client, ...) 하나와 log_in_again(...), SECRETS 와 assert_no_secrets(texts, log_text, extra). 다섯 파일이 비밀 검사를 이것으로 한다. 종목 자료 테스트가 이제 비밀번호·계좌번호도 본다.
겪은 일: 처음 기준 실행이 #148 의 테스트와 같은 테스트 DB 를 써서 잠금에 26분 멈췄다. 멈춘 실행을 끝내고 혼자 다시 돌리니 재현되지 않았다.

### 2026-12-18 11:22 after 1~2. 테스트·검사 통과 · 커밋 · 푸시 · PR

pytest 663 passed (앞뒤 같음), ruff·format·함수 길이 통과. 소스는 바뀌지 않아 화면 검사는 돌리지 않았다.
PR https://github.com/timonPark/krx-trade-scenario/pull/152

### 2026-12-18 12:10 after 4. 머지

사용자가 머지를 지시했다.

### 2026-12-18 12:10 after 5. 회고

1. 도구: 백엔드 테스트는 테스트 DB 하나(krx_trade_scenario_test)를 쓰므로, 두 작업 폴더에서 동시에 돌리면 TRUNCATE 가 잠금에 걸려 멈춘다
   - 겪은 일: #147·#148 을 서브에이전트 둘이 같이 돌리다 26분 멈췄다. 하나씩 돌리니 됐다
   - 고칠 곳: backend/tests/conftest.py 의 TEST_DATABASE 를 작업 폴더(또는 환경 변수)마다 다르게 하거나, CLAUDE.md "실행과 검사"에 "백엔드 테스트는 한 번에 하나"를 적는다

### 2026-12-18 12:10 after 6. 최종 기록

결과: 테스트의 두 번째 계정 준비, 로그인 도우미, 비밀 검사가 conftest 한 곳에 있다. PR #152 머지.
