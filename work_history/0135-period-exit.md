# #135 기본 안: 20거래일이 지나면 남은 보유를 판다

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/135 |
| 브랜치 | issue/135-period-exit |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-17 14:57 |
| 완료 시간 | 2026-12-17 15:50 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/136 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-17 15:15 | after 3. PR 확인 대기 | 2026-12-17 15:50 |

## 이력

### 2026-12-17 14:57 before 1~5. 이슈 읽기 · 브랜치 · 기록 · 진행 표시

이슈 #135 (마일스톤 M3.5, 라벨 FEAT, 에픽 #113). 막는 이슈 없음. #116 브레인스토밍에서 사용자가 정한 "20거래일이 지나면 판다"를 실제 기본 안에 넣는 이슈로 등록했고, 사용자가 "진행하세요"라고 했다. 원래 브랜치 main. main 최신에서 issue/135-period-exit 를 만들었다.

### 2026-12-17 14:58 before 6~9. 브레인스토밍 · 카테고리 · 과거 기록 · 플랜

- 되짚기: 사용자가 정한 대로 첫 매수 뒤 20거래일이 지나도 손절·목표로 안 팔린 보유는 21일째 장 시작에 시장가로 모두 판다. "기간 알림"을 이 매도 규칙으로 바꾸고, 새 역할 time_exit 를 둔다.
- 이슈 등록 때 처음 보는 눈이 물은 둘을 이슈에 정해 두었다: 기간 매도로 모두 팔면 완료, 기간 매도 뒤에는 증액이 막힌다. time_exit 는 반드시 있어야 하는 것은 아니고, 있으면 시장가 전량 매도이고 일수가 period_days 와 같아야 한다.
- 이슈의 완료 기준 "21일째 장 시작에 증액과 기간 매도가 함께 맞으면 매도만"은 기본 안에서는 생기지 않는다 (증액은 장 마감 규칙). 매도 역할의 동작이라 판정 테스트에서 장중 규칙 둘을 붙여 확인한다 (Claude 가 정함).
- 여쭐 것 없음 (사용자가 이미 정함).
- 만들 것: model Role 에 time_exit, validation(행동·시장가·일수), judge SELL_ROLES, basis 의 기간 매도 규칙과 증액 막기, 테스트, 문서 다섯. 만들지 않을 것: 텔레그램 코드, 7장 예시.
- 카테고리: FEAT.
- 과거 기록: work_history/0103 (기본 안 전략 계산), 0100 (전략 모델과 검사).
- 플랜:
  1. 테스트 먼저 (기본 안 규칙 목록, 21일째 매도·20일째 없음, 1차 목표 뒤 남은 수량, 기간 매도 뒤 증액 막힘, 검사 셋, 매도 우선) → 확인: 실패
  2. model·validation·judge·basis 고침 → 확인: 통과
  3. 문서 다섯 → 확인: diff
  4. 실행과 검사 전부

### 2026-12-17 15:07 FEAT 1~2. TDD · 테스트·검사 통과

- 테스트 먼저: 기본 안 규칙 목록(기간 매도, 증액의 막는 규칙), 21일째 장 시작 10주 시장가 매도·20일째 없음, 1차 목표 뒤 남은 4주만, 기간 매도 뒤 증액 없음, time_exit 검사(시장가·행동·일수), 같은 확인의 매수보다 기간 매도 우선. 여섯이 실패하는 것을 봤다.
- 구현: model Role 에 time_exit. validation 의 ROLE_ACTIONS(time_exit → SellAll), MARKET_ROLES(손절·기간 매도는 시장가), period_exit_problems(일수 = period_days). judge SELL_ROLES 에 time_exit. basis 에 PERIOD_EXIT·period_exit_rule("open", DaysSinceRule(진입, 20), SellAll()), 증액의 blocked_by 에 기간 매도, "기간 알림" 삭제.
- 문서: strategy-basis-v2.md 2.6 기간, REQUIREMENTS 4장 완료·6장 기간, workflow.md #11·#14, TRD 5장 역할, GLOSSARY 완료·기간 매도(새 용어).
- 검사: pytest 600 passed, ruff check·format·함수 길이 통과, 프론트 99 passed·lint·build·check:api 통과 (API 타입 변화 없음).

### 2026-12-17 15:15 FEAT 3~5. 코드 리뷰 · 리뷰 검증 · 반영

| 도구 | 모델 | 걸린 시간 |
|---|---|---|
| Claude Code | 서브에이전트 (Opus 5.5) | 약 88초 |
| Codex | gpt-6-astra | 44초 |
| agy | Gemini 4 Neon (Medium) | 164초 (앞뒤 git status 같음) |

| 지적한 도구 | 파일:줄 | 내용 | 판정 | 확인한 것 / 부적합 이유 |
|---|---|---|---|---|
| Codex, Claude, agy | validation.py:73 | 조건 없는 time_exit, 진입이 아닌 규칙으로 센 time_exit 가 검사를 통과한다 (첫 장 시작에 전량 매도될 수 있다) | 적합 | 진입 규칙 뒤 거래일 조건이 꼭 있게 했다. test_a_period_exit_counts_from_the_entry. 이 검사를 끄면 실패하는 것을 봤다 |
| Claude, agy | basis.py:285 | 기간 매도만 once=True 라 일부 체결되면 남은 보유를 다시 팔지 않는다 | 적합 | once=False. 일부만 팔린 뒤 다음 장 시작에 남은 3주를 파는 테스트. once 를 되돌리면 실패하는 것을 봤다 |
| agy | judge.py:235 | 장 시작+장중 확인에서 시가가 목표가 이상이면 목표 매도(지정가)가 기간 매도보다 먼저 나간다 | 적합 | JUDGING_ORDER(손절 0, 기간 매도 1, 나머지) 로 판정 차례를 정했다. 233,000원 시가에 기간 매도 10주만 나가는 테스트. time_exit 를 차례에서 빼면 실패하는 것을 봤다 |
| Codex, Claude | strategy-basis-v2.md:107 | "목표가 아래에서 팔리므로 이익도 작다"는 시가가 뛰면 틀린다 | 적합 | 판정 차례와 시장가라는 사실로 고쳐 적었다 |
| Claude | basis.py:285 | 21일째 장 시작을 놓친 날의 동작이 문서·테스트에 없다 | 적합 | 22일째 장 시작에 파는 테스트를 더하고 2.6 에 적었다 |
| Claude | strategy-basis-v2.md:79, TRD.md:209 | 증액을 막는 규칙에 기간 매도가 빠졌다 | 적합 | 두 곳에 더했다. TRD.md:263 은 7장 예시 전략의 대응표라 그대로 둔다 |
| Claude, agy | 빠진 테스트 | 보유 0 인 21일째, 시가가 손절가 이하인 21일째, 증액 100% 도 기간 매도 뒤 막힘 | 적합 | 세 테스트를 더했다. 기간 매도의 막는 규칙을 빼면 증액 막힘 테스트가 실패하는 것을 봤다 (첫 assert 에서 실패) |
| Claude | validation.py:39·78 | MARKET_ROLES 이름과 한 글자 변수 c | 적합 | MARKET_SELL_SUBJECTS, condition·count 로 바꿨다 |
| Claude | GLOSSARY.md:115 | 영어 이름 Period exit 와 역할 이름 time_exit 가 다르다 | 적합 | 용어집에 역할 이름과의 관계를 적었다. 역할 이름은 이슈가 정한 그대로 둔다 |
| Claude | test_strategy_judge.py:325 | 완료 기준의 "21일째 장 시작에 증액과 함께"를 장중 규칙 둘로 확인했다 | 적합 (알림) | 기본 안에서는 생기지 않는 조합이라 그렇게 했다 (before 6~9 이력). PR 본문에 밝힌다 |

반영 뒤 검사: pytest 606 passed, ruff check·format·함수 길이 통과, 프론트 99 passed·lint·build·check:api 통과.

### 2026-12-17 15:15 after 1~2. 테스트·검사 통과 · 커밋 · 푸시 · PR

검사는 반영 뒤 결과와 같다 (pytest 606 passed, 나머지 통과). PR https://github.com/timonPark/krx-trade-scenario/pull/136 . 화면 변경 없음.

### 2026-12-17 15:50 after 3~4. PR 확인 · 머지

사용자가 머지하라고 했다. 추가 의견 없음.

### 2026-12-17 15:50 after 5. 회고

1. 이슈: 실제 주문 규칙을 더하는 이슈의 완료 기준에 "같은 확인에서 다른 규칙과 함께 맞을 때"와 "확인을 놓치거나 일부만 체결될 때"를 처음부터 넣는다
   - 겪은 일: 판정 차례(목표보다 기간 매도 먼저)와 once=False(일부 체결)를 리뷰 세 도구가 잡았다. 초안 점검과 처음 보는 눈은 이것을 묻지 않았다 (FEAT 3~5 이력).
   - 고칠 곳: docs/issue-workflow/registration.md 초안 점검 7번 "빠지기 쉬운 경우"에 "주문 규칙이면: 같은 확인의 다른 규칙과의 차례, 확인을 놓친 날, 일부 체결"을 예로 더한다.
2. 도구: 따옴표 없는 heredoc 으로 이슈 초안을 고치다 백틱 안의 파일 이름이 명령으로 실행돼 사라졌다
   - 겪은 일: 이슈 #135 본문 한 문장이 빈 채로 발행돼 gh issue edit 로 고쳤다.
   - 고칠 곳: CLAUDE.md 또는 registration.md 의 발행 절에 "본문 파일을 고칠 때는 `<<'EOF'` 처럼 따옴표 친 heredoc 만 쓴다"를 적는다.

### 2026-12-17 15:50 after 6. 최종 기록

결과: PR #136 을 squash 머지했다. 기본 안은 첫 매수 뒤 20거래일이 지난 날(21일째) 장 시작에 남은 보유를 시장가로 모두 판다 (역할 time_exit). 판정 차례는 손절 → 기간 매도 → 나머지, 기간 매도 뒤 증액은 막힌다. 문서 다섯과 용어집을 고쳤다.
