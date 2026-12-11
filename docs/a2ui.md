# A2UI: 화면을 A2UI 로 그리기

AI 결과 화면을 A2UI(Agent-to-User Interface)로 그리기 위해 확인한 사실과 정한 것이다 (#79, #80). 고정 데이터 화면은 A2UI 를 쓰지 않고 디자인 시스템 컴포넌트로 그린다 (REQUIREMENTS 2장 "화면", TRD 3장 "화면 그리기").

출처는 공식 문서와, 2026-12-11 에 임시 폴더(저장소 밖)에서 한 작은 시험이다. 시험은 React 19, `@a2ui/react` 0.17.0, `@a2ui/web_core` 0.17.0, vitest(jsdom), Testing Library, Vite 로 했다.

- A2UI 1.0 명세: https://a2ui.org/specification/v1.0-a2ui/
- 기본 컴포넌트 안내: https://a2ui.org/specification/v1.0-basic-catalog-implementation-guide/
- 데이터 연결: https://a2ui.org/concepts/data-binding/
- 렌더러 SDK: https://a2ui.org/concepts/sdks/#renderer-sdk
- 1.0 발표 (2026-11-11): https://developers.googleblog.com/en/a2ui-1-0-generative-ui
- React 렌더러: https://github.com/a2ui-project/a2ui/tree/main/typescript/renderers/react

표기: **확인함** 은 문서나 시험으로 확인한 것, **확인하지 못함** 은 확인하지 못한 것이다.

## 정한 것

| 무엇 | 정한 것 | 이유 |
|---|---|---|
| 렌더러 | 공식 `@a2ui/react` + `@a2ui/web_core`, 버전을 고정한다 (0.17.0) | React 19 를 받고, jsdom 테스트와 Vite 빌드가 시험에서 됐다. 0.x 라 바뀔 수 있어 고정한다 |
| 표 | 표 컴포넌트 `Table` 하나를 직접 만들어 카탈로그에 더한다 | 기본 컴포넌트에 표가 없다. 직접 만든 `Table` 은 `<table>` 역할과 이름을 지키고, 행을 데이터 경로로 받는다 (시험에서 됨) |
| 카탈로그 | `frontend/src/a2ui/catalog.ts` 의 `aiResultCatalog` 하나: 기본 배치 컴포넌트(`Text`, `Row`, `Column`, `List`)와 디자인 시스템 컴포넌트(`Table`, `StatGrid`, `Heading`, `Note`). 서식 함수는 등록하지 않는다 | 기본 카탈로그에 컴포넌트를 더하는 방법이 따로 없어 새 카탈로그로 묶는다. 카탈로그에 없는 컴포넌트는 그려지지 않는다 (테스트) |
| 목록 값 | 표의 행, 수치 칸, 안내 문구는 `CommonSchemas.DataBinding`(경로만)으로 받는다. 경로가 가리킨 값의 모양을 확인해 맞는 항목만 그린다 | `DynamicValue` 는 직접 쓴 값도 받아, AI 가 돈 값을 화면에 직접 쓸 수 있었다 (#80 리뷰). 경로 대신 값을 쓴 메시지는 받지 않는다 (테스트) |
| 값이 있을 때만 보이는 부분 | 그 부분을 목록(`List`)으로 두고, 데이터에 0개 또는 1개짜리 배열을 넣는다 | 1.0 에 보이고 숨기는 속성이 없다. 목록은 빈 배열이면 아무것도 그리지 않는다 (시험에서 됨) |
| 숫자 서식 | 데이터를 넘기기 전 코드에서 글자로 만든다 ("100,000", "1,250,000,000원", "계산할 수 없음") | A2UI 의 `formatNumber` 는 소수 자릿수 기본값이 로케일에 따라 다르다. 지금 화면의 서식 함수를 그대로 쓰면 값이 바뀌지 않는다 |
| 쓰는 곳 | AI 프롬프트의 결과 화면만 (M4). 고정 데이터 화면은 쓰지 않는다 | 사용자가 정함 (2026-12-11). #80 에서 "종목 자료"를 A2UI 로 그렸다가 이 기준으로 디자인 시스템 컴포넌트로 되돌렸다 |
| 값 | AI 는 화면 구성만 만들고, 돈이 걸린 값은 데이터 경로로만 가리킨다 | 보이는 값과 실행하는 값이 같아야 한다 |
| 겉모습 | 카탈로그에 디자인 시스템 컴포넌트(`Table`, `StatGrid`, `Heading`, `Note`)를 등록한다. 기본 배치 컴포넌트의 `--a2ui-*` 변수는 시안 색에 맞춘다 (`index.css`) | 고정 화면과 AI 화면이 같은 디자인을 쓴다 |

## 1. 메시지

**확인함** (명세)

- 에이전트가 보내는 메시지는 JSON 객체 하나에 아래 키 가운데 하나만 갖는다: `createSurface`, `updateComponents`, `updateDataModel`, `deleteSurface`, `callRendererFunction`, `agentFunctionResponse`. 모두 `"version": "1.0"` 을 함께 갖는다.
- `createSurface`: `surfaceId`, `catalogId`, `components`(선택), `dataModel`(선택). 둘을 함께 보내면 데이터를 먼저 적용한다. 그래서 이 저장소는 메시지 하나로 화면을 만든다.
- `updateComponents`: `surfaceId`, `components`. 컴포넌트는 평평한 배열이고 id 로 서로 가리킨다. 하나는 `"id": "root"` 다.
- `updateDataModel`: `surfaceId`, `path`(JSON Pointer, 없으면 전체), `value`. `value` 가 `null` 이면 그 자리를 지운다.
- 예전 이름(`surfaceUpdate`, `dataModelUpdate`, `beginRendering`)은 v0.8 의 것이다.

```json
{
  "version": "1.0",
  "createSurface": {
    "surfaceId": "stock",
    "catalogId": "https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json",
    "components": [
      { "id": "root", "component": "Card", "child": "body" },
      { "id": "body", "component": "Text", "text": { "@path": "/title" } }
    ],
    "dataModel": { "title": "068270 현재가" }
  }
}
```

**확인하지 못함**: 없음.

## 2. 데이터 연결과 목록 반복

**확인함** (데이터 연결 문서, 시험)

- 값 자리는 `{"@path": "/price"}` 처럼 JSON Pointer(RFC 6901)로 가리킨다. 그냥 쓴 값은 글자 그대로다.
- 목록은 `"children": {"path": "/daily", "componentId": "dayRow"}` 로 쓴다. 배열의 항목마다 `dayRow` 를 한 번씩 그리고, 그 안에서는 `/` 없는 경로(`"day"`)가 그 항목을 가리킨다.
- 시험: 일봉 두 개를 넣자 두 줄이 그려졌고, `updateDataModel` 로 `/daily` 를 빈 배열로 바꾸자 줄이 사라졌다.
- 글자 합치기: `{"@call": "formatString", "args": {"value": "${/code} 현재가"}}` → "068270 현재가" (시험에서 됨).

**확인하지 못함**: 없음.

## 3. 값이 있을 때만 보이는 부분

**확인함**

- 1.0 명세와 기본 컴포넌트 안내에 보이고 숨기는 속성이 없다. `@accessibility` 의 `hidden` 은 화면 읽기 프로그램에만 숨긴다(`aria-hidden`, `inert`).
- 방법: 그 부분을 `List` 로 두고 데이터에 `[]`(숨김) 또는 `[{...}]`(보임)를 넣는다. 빈 목록은 항목을 그리지 않는다 (시험). 빈 목록의 바깥 틀(`role="list"` 인 빈 `div`)은 남는다.

**확인하지 못함**: 빈 목록의 바깥 틀이 화면에 여백을 남기는지. #80 에서 고정 화면을 A2UI 로 그리지 않기로 해 앱에서 보지 못했다. M4 의 AI 결과 화면에서 본다.

## 4. 컴포넌트

**확인함** (기본 컴포넌트 안내, React 렌더러 README, 시험)

- 기본 컴포넌트 18개: 배치 `Row`, `Column`, `List`, `Card`, `Tabs`, `Modal`, `Divider`. 내용 `Text`, `Image`, `Icon`, `Video`, `AudioPlayer`. 입력 `Button`, `TextField`, `CheckBox`, `ChoicePicker`, `Slider`, `DateTimeInput`.
- **표(Table)는 없다.** 안내는 `Row` 와 `Column` 을 겹쳐 격자를 만들라고 한다. 그러면 표의 역할(table, row, cell)이 없어진다.
- `Card` 는 자식을 하나만 갖는다.
- 직접 만든 컴포넌트: Zod 스키마로 API 를 정하고(`{ name: 'Table', schema: z.object({...}) }`), `createComponentImplementation(api, ({props}) => <table>...)` 로 React 를 쓴다. 데이터 경로로 값을 받을 속성은 `CommonSchemas.DynamicValue`(`@a2ui/web_core/v1_0` 에서 가져옴) 같은 동적 타입으로 적어야 경로가 값으로 풀린다. `z.any()` 로 적으면 풀리지 않았다 (시험).
- 카탈로그: `new Catalog(<id>, '1.0', [A2uiText, A2uiCard, A2uiColumn, A2uiList, A2uiRow, Table], BASIC_FUNCTIONS)`. 기본 컴포넌트와 함수는 `@a2ui/web_core/catalogs/basic/v1` 에서 가져온다. 시험에서 이 카탈로그로 `Card` 안의 `Table` 이 `getByRole('table', { name: '지표' })` 로 찾아지고 행 수가 맞았다.

**확인함** (#80): 타입은 `ReactA2uiComponentProps<ResolveA2uiProps<InferredComponentApiSchemaType<Api>>>` 와 `Catalog<ReactCatalogComponent>`, API 상수의 `satisfies ComponentApi` 로 `as never` 없이 맞았다 (`npm run build` 통과).

**확인하지 못함**: 없음.

## 5. React 렌더러

**확인함** (npm, README, 시험)

- 패키지: `@a2ui/react` 0.17.0 과 `@a2ui/web_core` 0.17.0 (2026-12-01 갱신), 라이선스 Apache-2.0. 저장소 https://github.com/a2ui-project/a2ui.
- 함께 받는 것: `zod` ^3.25.76 (react 와 같이 받는 쪽이 설치), `lit`, `markdown-it`, `@preact/signals-core` 등.
- 받는 React: `^17 || ^18 || ^19`. 이 저장소는 19.3.
- 쓰는 법: `new MessageProcessor([catalog])` 를 만들고 `processMessages([...])` 로 메시지를 넣은 뒤, `processor.model.surfacesMap` 의 surface 를 `<A2uiSurface surface={surface} />` 로 그린다. 하나의 processor 가 v0.8, v0.9, v0.9.1, v1.0 메시지를 모두 받는다.
- 기본 컴포넌트는 Lit 으로 만든 웹 컴포넌트(`<a2ui-card>`, `<a2ui-basic-text>` 등)이고, **Shadow DOM 을 쓰지 않는다**. 글자가 바깥 DOM 에 그대로 있어 Testing Library 의 `getByText`, `getByRole` 로 찾아진다. `List` 는 `role="list"`·`listitem` 을 붙인다 (시험).
- 스타일: `injectBasicCatalogStyles()` 가 기본 스타일을 문서에 넣고, 모양은 CSS 변수 `--a2ui-color-primary`, `--a2ui-color-background`, `--a2ui-color-on-background`, `--a2ui-color-border`, `--a2ui-border-radius`, `--a2ui-font-size-m`, `--a2ui-spacing-m` 등으로 바꾼다. 1.0 은 `createSurface` 에 `theme` 을 넣지 못한다.
- Vite 빌드: 시험 앱(카드와 글자 하나)이 빌드됐다. 묶음 파일이 약 740 kB(압축 전)로, 지금 화면(약 238 kB)보다 500 kB 가량 커진다. 같은 네트워크에서만 여는 화면이라 받아들인다.

**확인하지 못함**: 지금 화면의 `index.css` 와 기본 스타일이 함께 있을 때 서로 덮어쓰는지. #80 에서 앱에 A2UI 를 그리지 않아 보지 못했다. M4 에서 본다.

## 6. 서식 함수

**확인함** (명세, 시험)

- 기본 함수: `formatString`, `formatNumber`(`value`, `decimals`, `grouping`), `formatCurrency`(`value`, `currency`), `formatDate`(`value`, `format`), `pluralize`, 검사 함수 `required`, `regex`, `length`, `numeric`, `email`, 논리 `and`, `or`, `not`, `openUrl`.
- `formatNumber` 는 플랫폼 로케일 서식을 쓰고, 소수 자릿수 기본값이 로케일에 따라 0 또는 2 다. 시험에서 100000 → "100,000".
- 그래서 이 저장소는 숫자 서식을 A2UI 함수에 맡기지 않고 코드에서 글자로 만든다 ("정한 것" 표).

**확인하지 못함**: 없음.
