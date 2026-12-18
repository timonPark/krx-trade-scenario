# #156 테스트 DB 이름을 작업 폴더에 따라

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/156 |
| 브랜치 | issue/156-test-db-per-worktree |
| 이슈 카테고리 | CHORE |
| 시작 시간 | 2026-12-18 13:10 |
| 완료 시간 | |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/157 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-18 12:49 | after 3. PR 확인 대기 | |

## 이력

### 2026-12-18 13:10 before 1~9. 이슈 읽기 · 브랜치 · 기록 · 진행 표시 · 브레인스토밍 · 카테고리 · 과거 기록 · 플랜

#147 회고 제안을 사용자가 적절로 골라 "등록하고 진행"을 지시했다 (에픽 #155). 발행 전 확인은 건너뛰었고, 처음 보는 눈 점검은 했다: 다섯 곳(어느 폴더 기준, 해시 방법, 상수를 어떻게 바꿀지, 테스트 방법, README 명령)을 초안에 정해 넣었다.
플랜: 1. 이름 함수와 테스트 → 확인: tmp_path 로 폴더·파일 .git. 2. README → 확인: 목록·지우기 명령을 실제로 돌림. 3. 두 작업 폴더 동시 실행 → 확인: 둘 다 끝남.

### 2026-12-18 12:49 CHORE 1. 설정

tests/conftest.py: database_name_for(repo_root) — .git 이 폴더면 krx_trade_scenario_test, 파일이면 루트 경로 sha256 앞 8자를 붙인다. TEST_DATABASE = database_name_for(REPO_ROOT) 를 세 곳(주소, 만들기, 안전 검사)이 그대로 쓴다. 이름 함수를 test_ 로 시작하지 않게 지었다 (테스트 모듈이 가져오면 pytest 가 테스트로 모은다). backend/README.md 의 설명과 목록·지우기 명령.
동시 실행 확인(사람 확인 기준): 임시 worktree 를 만들어 두 곳에서 test_auth·test_login_lock·test_buying_power·test_ip_check 를 동시에 돌렸다 → 둘 다 70 passed, 43초. DB 는 krx_trade_scenario_test 와 krx_trade_scenario_test_840c57a0. README 의 지우기 명령으로 임시 DB 를 지웠다.
겪은 일: 처음 동시 실행이 0초에 끝났다. zsh 는 변수의 공백으로 파일 목록을 나누지 않아 경로 하나로 넘어갔다. 파일을 직접 적어 다시 돌렸다.

### 2026-12-18 12:49 after 1~2. 테스트·검사 통과 · 커밋 · 푸시 · PR

pytest 669 passed (667 + 새 테스트 2), ruff·format·함수 길이 통과. 화면은 바뀌지 않았다.
PR https://github.com/timonPark/krx-trade-scenario/pull/157
