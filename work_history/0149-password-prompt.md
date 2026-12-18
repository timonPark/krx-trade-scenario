# #149 비밀번호를 다시 받는 입력을 하나로

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/149 |
| 브랜치 | issue/149-password-prompt |
| 이슈 카테고리 | REFACTOR |
| 시작 시간 | 2026-12-18 10:35 |
| 완료 시간 | 2026-12-18 12:12 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/151 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-18 10:41 | after 3. PR 확인 대기 | 2026-12-18 12:12 |

## 이력

### 2026-12-18 10:35 before 1~9. 이슈 읽기 · 브랜치 · 기록 · 진행 표시 · 브레인스토밍 · 카테고리 · 과거 기록 · 플랜

구조 점검(2026-12-18) 3번 후보, 에픽 #146. 사용자가 고르고 "등록하고 바로 진행"을 지시했다. 모양은 구현 쪽이 정했다. #147·#148 과 파일이 겹치지 않아 서브에이전트가 따로 작업 폴더(worktree)에서 같이 진행했다.
플랜: 1. 훅과 화면 조각으로 빼고 두 화면이 쓴다 → 확인: 화면 테스트 앞뒤 통과. 2. 두 화면 조각의 DOM 을 앞뒤로 그려 비교한다 → 확인: 같다.

### 2026-12-18 10:41 REFACTOR 1. 리팩터링

usePasswordPrompt(passwordPromptForm.ts)와 <PasswordPrompt>(PasswordPrompt.tsx). 매수 가능 금액 줄과 IP 칸이 쓴다. 이름에 Action 을 쓰지 않았다 (GLOSSARY 의 "행동(Action)"은 규칙이 하는 일). 훅을 .ts 로 뺀 것은 lint 의 only-export-components 때문, 파일 이름을 passwordPromptForm 으로 한 것은 macOS 의 대소문자 무시 때문.
화면 테스트 99 passed 앞뒤 같음. 두 화면 조각을 jsdom 으로 그린 HTML 이 앞뒤로 같다 (668 바이트, diff 없음).

### 2026-12-18 10:41 after 1~2. 테스트·검사 통과 · 커밋 · 푸시 · PR

npm test 99 passed, lint, build, check:api 통과. 백엔드는 바뀌지 않아 돌리지 않았다.

### 2026-12-18 12:12 after 4. 머지

사용자가 머지를 지시했다. #148·#149 를 함께 머지한 main 에서 화면 test 99·lint·build·check:api 통과.

### 2026-12-18 12:12 after 5. 회고

없음. (테스트 DB 를 동시에 쓴 일은 #147 회고에 적었다.)

### 2026-12-18 12:12 after 6. 최종 기록

결과: 머지했다.
