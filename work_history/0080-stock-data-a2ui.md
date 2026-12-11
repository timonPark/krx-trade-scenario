# #80 종목 자료를 A2UI 로 그리기

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/80 |
| 브랜치 | issue/80-stock-data-a2ui |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-11 15:07 |
| 완료 시간 | 2026-12-11 15:57 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/85 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-11 15:56 | after 3. PR 확인 대기 | 2026-12-11 15:57 |

## 이력

### 2026-12-11 15:07 before 1. 이슈 식별자 받기

사용자가 "네 다음 작업 하세요"라고 했다. #79 가 막던 #80.

### 2026-12-11 15:07 before 2. 이슈 읽기

라벨 `FEAT`, 마일스톤 없음, 부모 에픽 #78. 막는 이슈 #79 CLOSED. 댓글 없음.

### 2026-12-11 15:07 before 3. 브랜치 생성

작업 폴더 깨끗함. 원래 브랜치 `main`. `main` 의 최신에서 `issue/80-stock-data-a2ui` 를 만들었다.

### 2026-12-11 15:07 before 4. 체크아웃

`git branch --show-current` → `issue/80-stock-data-a2ui`

### 2026-12-11 15:07 before 5. 이슈 기록 생성 · 진행 표시

이 파일을 만들었다. #80 → In Progress (에픽 #78 은 이미 In Progress).

### 2026-12-11 15:07 before 6. 브레인스토밍

되짚기: "종목 자료"의 결과 부분(현재가, 최근 5거래일 일봉, 지표, 받지 못한 자료)을 `docs/a2ui.md` 대로 A2UI 로 그린다. 입력칸·버튼·409/422 안내는 그대로. 화면 모양은 JSON 파일, 값은 `StockData` 를 바꾼 데이터.

정한 것 (Claude 가 정함, `docs/a2ui.md` 를 따름):
- 결과 부분은 이미 `.card` 안에 있으므로 A2UI `Card` 를 겹치지 않고 `Column` 을 뿌리로 둔다.
- 현재가·일봉 표·받지 못한 자료는 0/1개 `List` 로 보이고 숨긴다. 지표 표는 늘 보인다 (지금과 같음).
- 데이터 만드는 함수는 `stock.ts` 의 서식 함수를 그대로 쓴다. 지금 화면 테스트의 글자가 바뀌지 않게 한다.
- 화면 캡처: 개발 서버에 사용자가 로그인한 브라우저를 Aside 로 찍는다 (읽기만).

여쭐 것: 없음. 만들 것: 이슈 본문대로. 만들지 않을 것: 백엔드, 다른 화면. 완료 기준: 이슈의 여섯 가지. 카테고리 `FEAT`.

### 2026-12-11 15:07 before 7. 이슈 카테고리 확정

`FEAT`. 라벨과 같다.

### 2026-12-11 15:07 before 8. 과거 기록 확인

`0079-a2ui-research.md` (시험 코드와 정한 것), `0065-daily-indicators.md`·`0064-session-key-price.md` (종목 자료 화면과 테스트). 그 결과를 바탕으로 한다.

### 2026-12-11 15:07 before 9. 플랜 작성

1. `@a2ui/react`·`@a2ui/web_core` 0.17.0, `zod` 3 설치 → 확인: 기존 테스트 통과
2. 화면 테스트 먼저: 화면 모양 JSON 에 숫자가 없다 + 기존 종목 자료 테스트 그대로 → 확인: 새 테스트 실패
3. 카탈로그(`Table`), 화면 모양 JSON, `StockData` → A2UI 데이터 함수, `StockDataCard` 연결 → 확인: 종목 자료 테스트 모두 통과
4. 겉모습: `--a2ui-*` 를 시안에 맞춤, 개발 서버에서 보고 캡처 → 확인: 시안과 같은 색·간격
5. 명세서(TRD 2장·화면 그리기 절, REQUIREMENTS 6장 화면), 전체 검사

### 2026-12-11 15:10 FEAT 1. TDD

- `@a2ui/react`·`@a2ui/web_core` 0.17.0, `zod` 3.25.76 을 정확한 버전으로 설치했다. 기존 69 테스트 통과.
- 테스트 먼저: `tests/stockSurface.test.ts`(화면 모양 JSON 에 숫자 값이 없다)를 쓰고 실패(파일 없음)를 봤다. 기존 종목 자료 화면 테스트 6개는 고치지 않고 그대로 두어, A2UI 로 바꾼 뒤에도 같은 글자·역할로 보이는지를 지키게 했다.
- 구현: `src/a2ui/stock-data.layout.json`(화면 모양), `src/a2ui/Table.tsx`(표), `src/a2ui/catalog.ts`(기본 Text·Row·Column·List + Table), `src/stockSurfaceData.ts`(StockData → A2UI 데이터, 서식과 0/1개 목록), `src/StockSurface.tsx`(processor 와 `A2uiSurface`). `StockDataCard` 의 손으로 그린 표 코드를 지웠다.
- 처음 돌렸을 때 종목 자료 테스트 5개가 실패했다: `StockSurface.tsx` 와 `stockSurface.ts` 가 대소문자만 달라 macOS 에서 같은 파일로 풀렸다. 데이터 파일을 `stockSurfaceData.ts` 로 바꿔 70 passed.
- 타입: 시험(#79)의 `as never` 대신 `ReactA2uiComponentProps<ResolveA2uiProps<InferredComponentApiSchemaType<typeof TableApi>>>` 와 `Catalog<ReactCatalogComponent>` 로 맞췄다. oxlint 의 fast-refresh 경고로 표 컴포넌트를 `Table.tsx` 로 뺐다.
- 겉모습: `index.css` 에 `--a2ui-*` 를 시안 색(`--brand`, `--ink`, `--line`, `--card`)과 8px 모서리, 14px 글자로 맞추고, A2UI 기본값이 따르는 어두운 모드를 끄도록 `color-scheme: light`. 빌드 묶음 752 kB 로 Vite 경고 기준을 900 kB 로 올렸다 (docs/a2ui.md 5절).
- 명세서: TRD 2장 화면 줄, TRD 3장 "화면 그리기" 절, REQUIREMENTS 6장 "화면".

### 2026-12-11 15:25 FEAT 1. TDD (방향 바뀜)

- 사용자가 A2UI 로 그린 화면을 확인한 뒤, 시안의 디자인 시스템을 적용해 달라고 했다. 시안의 `stat`(수치 칸), `h2`, 표, `note` 를 A2UI 카탈로그 컴포넌트(`StatGrid`, `Heading`, `Table`, `Note`)로 만들어 적용했다. `index.css` 에 시안의 표 스타일이 빠져 있어 함께 옮겼다.
- 사용자가 기준을 정했다 (2026-12-11): "고정 백엔드 결과는 디자인 시스템 컴포넌트로 페이지를 그리고, AI 프롬프트 결과처럼 동적으로 만드는 부분에 A2UI 를 쓴다." 사용자가 Claude 의 이해(종목 자료는 React 로 되돌리고, 카탈로그는 M4 를 위해 남기며, AI 결과의 돈 값은 데이터 경로로만)를 확인하고 "그렇게 진행하라"고 했다.
- 그래서: 디자인 컴포넌트를 `src/design.tsx`(StatGrid, Heading, Notice), `src/Table.tsx` 로 옮기고, "종목 자료"는 `stockView.ts`(표시용 값) + React 로 다시 그렸다. `StockSurface.tsx`, 화면 모양 JSON, 그 테스트를 지웠다. 묶음 크기가 239 kB 로 돌아와 Vite 경고 기준 변경도 되돌렸다. 디자인 `Note` 는 `submit.ts` 의 `Note` 타입과 이름이 겹쳐 `Notice` 로 했다 (A2UI 컴포넌트 이름은 `Note`).
- A2UI 카탈로그(`a2ui/catalog.ts`)는 AI 결과 화면용으로 남기고, 그 길을 지키는 테스트 `tests/a2uiCatalog.test.tsx` 를 더했다 (AI 가 보낼 법한 작성 가능 판정 구성 → 제목, 수치 칸, 표, 빨간 안내 칸이 그려지고 값은 데이터에서 온다). 카탈로그에서 `Note` 등록을 빼자 1 failed, 되돌림 `cmp` 같음.
- 명세서: REQUIREMENTS 2장에 "화면" 절(사용자 결정), 6장 "화면" 줄, TRD 2장 화면 줄, TRD 3장 "화면 그리기"(두 길), TRD 11장(AI 가 A2UI 구성을 안정적으로 만드는지 — M4), `docs/a2ui.md` "정한 것". #12 와 #78 에 댓글로 기준을 남겼다.

### 2026-12-11 15:27 FEAT 2. 테스트·검사 통과

`uv run pytest` → 273 passed, `ruff check` · `ruff format --check` 통과, 함수 길이 검사 종료 0, `npm test` → 70 passed, lint 0, build 0, `check:api` → 같다.

### 2026-12-11 15:51 FEAT 3. 코드 리뷰

세 도구에 같은 지시를 줬다. Claude 지적 15, agy 8, Codex 4. Codex 는 처음 백그라운드 실행에서 stdin 을 기다리며 15:27 부터 멈춰 있었고, 그동안 "아직 리뷰 중"이라고 확인 없이 답해 사용자에게 크게 혼났다. `< /dev/null` 을 붙여 다시 돌려 1분 만에 끝났다 (15:47~15:48). agy 실행 앞뒤 `git status` 같음.

### 2026-12-11 15:51 FEAT 4. 리뷰 검증

| # | 지적 (도구) | 판정 | 확인한 것 |
|---|---|---|---|
| 1 | 카탈로그가 "돈 값은 데이터 경로로만"을 강제하지 않음: `DynamicValue` 가 직접 쓴 값을 받고, 서식 함수도 등록됨 (셋 다, 높음) | 적합 | 직접 쓴 `items` 가 그대로 그려졌다. 목록 값을 `DataBinding` 으로 좁히고 서식 함수를 뺐다. 제목·설명 글자의 숫자는 스키마로 막지 못해 TRD 에 M4 검사로 적었다 |
| 2 | `listOf` 가 원소를 검사하지 않아 엉뚱한 데이터에 화면이 깨짐 (셋 다) | 적합 | `["한 줄"]` 이면 `cells.map` 에서 깨진다. zod 로 항목마다 확인해 맞는 것만 그린다 |
| 3 | 경로 대신 값, 카탈로그 밖 컴포넌트, 엉뚱한 모양의 테스트 없음 (셋 다) | 적합 | 더했다. 카탈로그 밖 컴포넌트는 오류 없이 그려지지 않는 것으로 확인했다 |
| 4 | `.note.warn`·`.note.info` CSS 없음 (Claude, agy) | 적합 | 시안에서 옮겼다 |
| 5 | key 가 값이라 겹칠 수 있음 (Claude, agy) | 적합 | 순서(index)로 바꿨다. 목록은 다시 정렬되지 않는다 |
| 6 | 표가 첫 칸 밖을 늘 오른쪽 정렬 (Claude) | 적합 | AI 표의 글자 칸에 맞지 않는다. `numeric` 을 더했다 |
| 7 | 위쪽 수치 칸(RSI·ATR·평균 거래대금)은 누가 정했는지 없고 테스트 없음 (Claude, agy) | 적합 | 디자인을 적용하며 Claude 가 시안의 `stat` 칸에 넣은 것이다. 테스트를 더했다 |
| 8 | `docs/a2ui.md` 가 코드·TRD 와 어긋남 (Claude, agy) | 적합 | 카탈로그 줄, 타입(확인함), 스타일·여백(M4 에서 봄)을 고쳤다 |
| 9 | 이름 `stockCatalog` (Claude, agy) | 적합 | `aiResultCatalog` 로 바꿨다 |
| 10 | 타입: API 상수, `as NoteTone`, 콜백 반환 타입 (셋 다) | 적합 | `satisfies ComponentApi`, 단언 제거, `stockView.ts` 콜백 반환 타입 |
| 11 | #80 에 바뀐 기준이 없음 (Claude, agy) | 적합 | #80 에 댓글을 남겼다 |
| 12 | GLOSSARY 에 새 용어 없음 (Claude) | 적합 | "디자인 시스템", "AI 결과 화면"을 더했다 |
| 13 | 앱이 안 쓰는 `--a2ui-*`·`color-scheme`·A2UI 의존성 (Claude) | 부적합 | 사용자가 AI 결과 카탈로그를 남기기로 했고 카탈로그 테스트가 쓴다. 쓰지 않는 코드는 빌드에서 빠진다 (239 kB) |

### 2026-12-11 15:51 FEAT 5. 반영

- 카탈로그: 목록 값 `DataBinding`, `validItems`(zod 로 항목 확인), 서식 함수 뺌, `aiResultCatalog`, `satisfies ComponentApi`. `Table` 에 `numeric`, key 는 순서. `.note.warn`·`.note.info`.
- 더한 테스트: 경로 대신 값(수치 칸·표·안내 칸 3개), 카탈로그 밖 컴포넌트, 엉뚱한 데이터 모양, 위쪽 수치 칸. 처음엔 카탈로그 이름을 바꾼 테스트라 6 failed 를 봤다. 지키는 줄을 바꿔 각각 실패를 봤다 (임시 폴더에 복사 → 바꿈 → 실행 → 되돌림 → `cmp` 같음): `DynamicValue` 로 되돌림, `A2uiVideo` 등록, 항목 확인 없이 단언, 수치 칸에서 지표 뺌 → 각각 1 failed.
- 문서: `docs/a2ui.md`(카탈로그, 목록 값, 타입 확인함, M4 에서 볼 것), TRD 3장(카탈로그가 막는 것과 못 막는 것), GLOSSARY.

### 2026-12-11 15:56 after 1. 테스트·검사 통과

`uv run pytest` → 273 passed, `ruff check` · `ruff format --check` 통과, 함수 길이 검사 종료 0, `npm test` → 76 passed, lint 0, build 0, `check:api` → 같다. 완료 기준의 "PR 에 화면 캡처"는 Claude 가 등록 때 덧붙인 것이라 사용자의 말에 따라 뺐다. 화면은 사용자가 개발 서버에서 직접 확인했다.

### 2026-12-11 15:56 after 2. 커밋 · 푸시 · PR

`issue/80-stock-data-a2ui` 에 커밋해 푸시했다. PR: https://github.com/timonPark/krx-trade-scenario/pull/85

### 2026-12-11 15:56 after 3. PR 확인

PR 주소를 알리고 멈췄다.

### 2026-12-11 15:57 after 4. 추가 작업 또는 머지

사용자가 "머지해주세요"라고 했다. `gh pr merge --squash` 로 머지한다.

### 2026-12-11 15:57 after 5. 회고

1. 이슈: 이슈 등록 때 사용자가 말하지 않은 완료 기준(PR 화면 캡처)을 덧붙이지 않는다
   - 겪은 일: #80 등록 때 Claude 가 "PR 에 화면 캡처를 붙인다"를 완료 기준에 넣었고, 마무리에서 캡처하려다 사용자가 "누가 그런 생각을 했냐"며 크게 화냈다.
   - 고칠 곳: `docs/issue-workflow/registration.md` 초안 점검에 "완료 기준에 사용자의 손이 드는 일(캡처, 직접 확인)을 넣을 때는 사용자 확인에서 따로 짚는다"를 더한다.
2. 도구: 백그라운드 `codex exec` 는 stdin 을 닫는다
   - 겪은 일: 리뷰의 Codex 가 stdin 을 기다리며 15분 넘게 멈췄고, 확인 없이 "아직 리뷰 중"이라고 답했다.
   - 고칠 곳: `docs/issue-workflow/code-review.md` 의 Codex 명령에 `< /dev/null` 을 붙인다.

### 2026-12-11 15:57 after 6. 최종 기록

결과: PR #85 로 `main` 에 들어갔다. "종목 자료"는 디자인 시스템으로 그리고, A2UI 는 AI 결과 화면용 카탈로그로 남겼다 (사용자가 정한 기준). 에픽 #78 의 마지막 하위 이슈라 에픽도 닫는다. 이 항목이 이 기록의 마지막이다.
