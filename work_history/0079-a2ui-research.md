# #79 A2UI 1.0 과 React 렌더러 확인

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/79 |
| 브랜치 | issue/79-a2ui-research |
| 이슈 카테고리 | RESEARCH |
| 시작 시간 | 2026-12-11 14:19 |
| 완료 시간 | 2026-12-11 15:03 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/84 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-11 14:24 | RESEARCH 2. 완료 확인 대기 | 2026-12-11 14:42 |
| 2026-12-11 14:44 | after 3. PR 확인 대기 | 2026-12-11 15:03 |

## 이력

### 2026-12-11 14:19 before 1. 이슈 식별자 받기

사용자가 "79번부터 하시죠"라고 했다.

### 2026-12-11 14:19 before 2. 이슈 읽기

라벨 `RESEARCH`, 마일스톤 없음, 부모 에픽 #78. 막는 이슈 없음. 댓글 없음.

### 2026-12-11 14:19 before 3. 브랜치 생성

작업 폴더 깨끗함. 원래 브랜치 `main`. `main` 의 최신에서 `issue/79-a2ui-research` 를 만들었다.

### 2026-12-11 14:19 before 4. 체크아웃

`git branch --show-current` → `issue/79-a2ui-research`

### 2026-12-11 14:19 before 5. 이슈 기록 생성 · 진행 표시

이 파일을 만들었다. #79, 에픽 #78 을 In Progress 로 표시했다.

### 2026-12-11 14:19 before 6. 브레인스토밍

되짚기: "종목 자료"를 A2UI 로 그리기(#80) 전에, A2UI 1.0 명세와 React 렌더러를 공식 문서와 작은 시험으로 확인해 `docs/a2ui.md` 에 적고, 렌더러·표 그리는 법·조건부 표시·jsdom 테스트·숫자 서식을 정한다. 어긋남 없음. 여쭐 것 없음 (겉모습은 사용자가 맡겼고 에픽에 시안으로 정해 둠). 만들 것: `docs/a2ui.md`, TRD 11장 줄. 만들지 않을 것: 저장소 코드. 시험은 임시 폴더에서 한다. 카테고리 `RESEARCH`.

### 2026-12-11 14:19 before 7. 이슈 카테고리 확정

`RESEARCH`. 라벨과 같다.

### 2026-12-11 14:19 before 8. 과거 기록 확인

`0061-toss-quote-apis.md`, `0003-toss-api-spec.md`: 공식 문서 → 실제 확인 → "확인함/확인하지 못함"과 출처로 문서에 적는 절차를 따른다. 이번에는 확인을 사용자 대신 임시 폴더의 시험으로 한다.

### 2026-12-11 14:19 before 9. 플랜 작성

1. 공식 문서(a2ui.org 1.0 명세, 컴포넌트 목록, 렌더러 문서, `@a2ui/react` 패키지)를 읽는다 → 확인: 이슈의 확인 항목마다 출처가 있다
2. 임시 폴더에서 `@a2ui/react` 를 React 19 + vitest(jsdom)로 그려 본다 (카드, 데이터 연결 글자, 목록 반복, 조건부 표시, 표) → 확인: 테스트가 글자와 역할을 찾는다
3. `docs/a2ui.md` 를 쓰고 TRD 11장을 고친다 → 확인: 완료 기준 다섯 가지
4. 사용자에게 완료 확인을 받는다

### 2026-12-11 14:24 RESEARCH 1. 조사

- 공식 문서(1.0 명세, 기본 컴포넌트 안내, 데이터 연결, 렌더러 SDK, React 렌더러 README)는 웹 읽기 서브에이전트가 읽었다. `npm view` 로 `@a2ui/react`·`@a2ui/web_core` 0.17.0, Apache-2.0, React `^17||^18||^19` 를 확인했다.
- 임시 폴더(저장소 밖) 시험, React 19 + vitest(jsdom) + Testing Library:
  - 기본 카탈로그로 `Card` > `Column` > `Text`(`formatNumber` 로 100,000) + `List`(일봉 두 줄) → `getByText` 로 찾음. `/daily` 를 빈 배열로 바꾸자 줄이 사라짐. 2 passed.
  - 직접 만든 `Table`(Zod API + `createComponentImplementation`) + 기본 컴포넌트를 묶은 카탈로그 → `getByRole('table', { name: '지표' })`, 행 3개. 처음엔 행 속성을 `z.any()` 로 적어 경로가 풀리지 않아 실패했고, `CommonSchemas.DynamicValue`(`@a2ui/web_core/v1_0`)로 바꿔 통과했다.
  - 기본 컴포넌트는 Lit 웹 컴포넌트지만 Shadow DOM 을 쓰지 않아 글자와 `role="list"` 가 바깥 DOM 에 있다.
  - Vite 빌드: 됨. 묶음 약 740 kB(지금 화면 238 kB).
- 정한 것: 공식 렌더러 0.17.0 고정, 표는 직접 만든 `Table`, 이 저장소 카탈로그 하나, 조건부 표시는 0/1개 목록, 숫자 서식은 코드에서, 겉모습은 `--a2ui-*` 변수를 시안에 맞춤.
- `docs/a2ui.md` 를 썼다. TRD 11장에 "A2UI 기본 스타일과 index.css, 타입 설정" 줄을 더했다.

### 2026-12-11 14:24 RESEARCH 2. 완료 확인

판단: 완료 기준 다섯 가지를 채웠다 (메시지·데이터 연결·목록·컴포넌트·설치, 표 그리는 법, 숫자 서식, 조건부 표시와 jsdom, 렌더러 하나). 남은 것: 기본 스타일과 `index.css` 의 충돌, TypeScript 타입 맞춤 — 저장소 화면에 넣어 봐야 알 수 있어 #80 에서 본다. 사용자에게 알리고 멈춘다.

### 2026-12-11 14:42 RESEARCH 2. 완료 확인 (답)

사용자가 문서를 Obsidian 으로 띄워 보고, 핵심만 검토해 달라고 했다. 정한 것 다섯 가지를 검토해 문제없다고 답했고, 사용자가 "PR 올리세요"라고 했다 (조사 완료).

### 2026-12-11 14:44 after 1. 테스트·검사 통과

문서만 바뀌었지만 모두 돌렸다. `uv run pytest` → 273 passed, `ruff check` · `ruff format --check` 통과, 함수 길이 검사 종료 0, `npm test` → 69 passed, lint 0, build 0, `check:api` → 같다.

### 2026-12-11 14:44 after 2. 커밋 · 푸시 · PR

`issue/79-a2ui-research` 에 커밋해 푸시했다. PR: https://github.com/timonPark/krx-trade-scenario/pull/84

### 2026-12-11 14:44 after 3. PR 확인

PR 주소와 "화면 변경 없음"을 알리고 멈췄다.

### 2026-12-11 15:03 after 4. 추가 작업 또는 머지

사용자가 "머지해주세요"라고 했다. 추가 의견 없음. `gh pr merge --squash` 로 머지한다.

### 2026-12-11 15:03 after 5. 회고

1. 워크플로우: RESEARCH 완료 확인에서 사용자에게 문서를 읽게 하지 않고, 정한 것마다 Claude 의 검토 판정을 붙여 말한다
   - 겪은 일: 완료 확인 뒤 사용자가 문서를 Obsidian 으로 띄웠고, "내가 봐야 할 게 뭐냐"고 물었다. "정한 것 표를 보라"고 하자 "나보고 다 보라고 하지 말고 네가 핵심만 검토해서 말하라"고 했다 (RESEARCH 2).
   - 고칠 곳: `docs/issue-workflow/categories.md` RESEARCH 2 에 "정한 것마다 Claude 의 판정(문제없음, 또는 걸리는 점과 대안)을 붙인다. 사용자에게 문서를 읽으라고 하지 않는다"를 더한다.

### 2026-12-11 15:03 after 6. 최종 기록

결과: 완료 기준 다섯 가지를 채웠고 PR #84 로 `main` 에 들어갔다. #80 이 `docs/a2ui.md` 를 따른다. 이 항목이 이 기록의 마지막이다.
