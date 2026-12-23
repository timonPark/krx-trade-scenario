# A2UI: 화면을 A2UI 로 그리기

AI 결과 화면을 A2UI(Agent-to-User Interface)로 그리기 위해 확인한 사실과 정한 것이다 (#79, #80, #160). 고정 데이터 화면은 A2UI 를 쓰지 않고 디자인 시스템 컴포넌트로 그린다 (REQUIREMENTS 2장 "화면", TRD 3장 "화면 그리기").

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
| 카탈로그 | `frontend/src/a2ui/catalog.ts` 의 `aiResultCatalog` 하나: 기본 배치 컴포넌트(`Text`, `Row`, `Column`, `List`)와 디자인 시스템 컴포넌트(`Table`, `StatGrid`, `Heading`, `Note`). 서식 함수는 등록하지 않는다. 문장 속에 값을 넣는 `formatString` 만 #170 에서 더한다 (7절) | 기본 카탈로그에 컴포넌트를 더하는 방법이 따로 없어 새 카탈로그로 묶는다. 카탈로그에 없는 컴포넌트는 그려지지 않는다 (테스트) |
| 목록 값 | 표의 행, 수치 칸, 안내 문구는 `CommonSchemas.DataBinding`(경로만)으로 받는다. 경로가 가리킨 값의 모양을 확인해 맞는 항목만 그린다 | `DynamicValue` 는 직접 쓴 값도 받아, AI 가 돈 값을 화면에 직접 쓸 수 있었다 (#80 리뷰). 경로 대신 값을 쓴 메시지는 받지 않는다 (테스트) |
| 값이 있을 때만 보이는 부분 | AI 결과 화면에서는 비어 있는 목록을 값 경로 목록에 넣지 않는다 (7절). A2UI 만으로 할 때는 그 부분을 목록(`List`)으로 두고 0개 또는 1개짜리 배열을 넣는다 | 1.0 에 보이고 숨기는 속성이 없다. 빈 목록은 간격 하나를 더 남긴다 (3절) |
| 숫자 서식 | 데이터를 넘기기 전 코드에서 글자로 만든다 ("100,000", "1,250,000,000원", "계산할 수 없음") | A2UI 의 `formatNumber` 는 소수 자릿수 기본값이 로케일에 따라 다르다. 지금 화면의 서식 함수를 그대로 쓰면 값이 바뀌지 않는다 |
| 쓰는 곳 | AI 프롬프트의 결과 화면만 (M4). 고정 데이터 화면은 쓰지 않는다 | 사용자가 정함 (2026-12-11). #80 에서 "종목 자료"를 A2UI 로 그렸다가 이 기준으로 디자인 시스템 컴포넌트로 되돌렸다 |
| 값 | AI 는 화면 구성만 만들고, 돈이 걸린 값은 데이터 경로로만 가리킨다. 검사 규칙은 7절 | 보이는 값과 실행하는 값이 같아야 한다 |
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

**확인함** (#160, 실제 `index.css` 와 카탈로그를 Chrome 에 그려 잼): 빈 목록의 바깥 틀은 높이가 0 이지만 `Column` 의 간격을 하나 더 남긴다. 두 글자 사이가 6px 에서 12px 가 된다. 항목이 있으면 목록은 왼쪽으로 12px 들여 쓴다(`--a2ui-list-padding`).

**확인하지 못함**: 없음.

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

**확인함** (#160, Chrome 에서 계산된 스타일을 견줌): `index.css` 와 기본 스타일은 서로 망가뜨리지 않는다.
- A2UI 화면을 그리기 전과 뒤에 고정 화면 컴포넌트(제목, 문단, 수치 칸, 표, 안내 칸, 입력칸, 버튼)의 색·글자·여백·테두리가 같다.
- `index.css` 의 `--a2ui-*` 값이 기본값을 이긴다(기본값은 `:where()`). A2UI 의 글자는 14px, `--ink` 색이고, `index.css` 를 끄면 16px, `#333` 이 된다.
- AI 화면 안의 수치 칸, 표, 제목이 고정 화면의 것과 같다. 너비 1000px 와 500px 에서 깨지지 않았다.

**확인하지 못함**: 없음.

## 6. 서식 함수

**확인함** (명세, 시험)

- 기본 함수: `formatString`, `formatNumber`(`value`, `decimals`, `grouping`), `formatCurrency`(`value`, `currency`), `formatDate`(`value`, `format`), `pluralize`, 검사 함수 `required`, `regex`, `length`, `numeric`, `email`, 논리 `and`, `or`, `not`, `openUrl`.
- `formatNumber` 는 플랫폼 로케일 서식을 쓰고, 소수 자릿수 기본값이 로케일에 따라 0 또는 2 다. 시험에서 100000 → "100,000".
- 그래서 이 저장소는 숫자 서식을 A2UI 함수에 맡기지 않고 코드에서 글자로 만든다 ("정한 것" 표).

**확인하지 못함**: 없음.

## 7. AI 가 만든 구성의 검사 (#160)

AI 매수 근거 판단(#170)과 전략 설명(#171)이 따르는 규칙이다. 하나라도 어긋나면 고쳐 쓰지 않고 작성 불가(작성 실패)다. 저장하기 전에 백엔드가 검사한다. 렌더러의 검사는 TypeScript 라 백엔드에서 쓸 수 없고, 아래처럼 놓치는 것도 있다.

### 주고받는 모양

- AI 는 `{"components": [...]}` 만 낸다. `createSurface` 메시지(`surfaceId`, `catalogId`, `dataModel`)는 코드가 만든다. AI 는 데이터를 쓰지 못한다.
- 코드는 AI 에게 **값 경로 목록**을 준다. 항목마다 경로, 종류, 뜻, 지금 값이 있다. 같은 목록으로 `dataModel` 을 만들고 검사한다.

```json
[
  { "path": "/v/price/stop", "kind": "text", "label": "손절가", "value": "202,000원" },
  { "path": "/v/ratio/addVolume", "kind": "text", "label": "증액에 필요한 거래량(평균 거래량의 몇 배)", "value": "1.5배" },
  { "path": "/stats/summary", "kind": "stats", "label": "요약 수치", "value": [{ "label": "손절가", "value": "202,000원" }] },
  { "path": "/tables/targets", "kind": "rows", "label": "목표 (칸 둘: 단계, 가격)", "value": [["1차 목표", "224,000원"]] },
  { "path": "/notes/missing", "kind": "lines", "label": "받지 못한 자료", "value": ["수급"] }
]
```

- 값은 단위까지 붙인 글자다. 코드가 서식을 끝낸 것이라 AI 가 단위를 더하지 않는다.
- 문장에 필요한 값은 배수까지 모두 목록에 넣는다(진입 범위의 폭 "0.5배", 증액 거래량 "1.5배"). 없으면 AI 가 "절반"처럼 한글로 풀어 쓴다.
- 비어 있는 목록은 넣지 않는다. 넣으면 AI 가 제목만 있는 빈 안내 칸을 그린다 (스무 번 가운데 한 번).

### 허용하는 컴포넌트와 칸

| 컴포넌트 | 칸 | 허용하는 값 |
|---|---|---|
| `Column`, `Row` | `children` | 컴포넌트 id 의 배열 |
| `Text` | `text` | 숫자 없는 글자, `{"@path": <text 경로>}`, 또는 `{"@call": "formatString", "args": {"value": <글자>}}`. 이 글자 안의 `${...}` 는 text 경로만 |
| | `variant` | `body`, `caption` |
| `Heading` | `text` | 숫자 없는 글자 |
| `Note` | `tone` | `danger`, `warn`, `ok`, `info` |
| | `title` | 숫자 없는 글자 |
| | `lines` | `{"@path": <lines 경로>}` |
| `StatGrid` | `items` | `{"@path": <stats 경로>}` |
| `Table` | `label`, `columns` 의 각 글자 | 숫자 없는 글자 |
| | `numeric` | `true`, `false` |
| | `rows` | `{"@path": <rows 경로>}` |

- 모든 컴포넌트에 `id` 와 `component` 가 있다. 표에 없는 컴포넌트와 칸은 어긋난 것이다 (`List`, `weight`, `@accessibility` 도 든다. 스무 번 동안 AI 가 쓴 적이 없고, `List` 는 상대 경로라 검사가 복잡해진다).
- `root` 가 하나 있고, id 는 겹치지 않고, 가리킨 id 가 모두 있고, `root` 에서 모두 닿고, 돌고 도는 연결이 없다.
- **돈이 걸린 값은 경로로만 넣는다.** 경로는 값 경로 목록에 있고 종류가 맞아야 한다. `${formatNumber(...)}` 같은 함수 호출은 목록에 없는 경로이므로 걸린다.
- 그냥 쓴 글자에 `${` 가 있으면 어긋난 것이다 (값으로 바뀌지 않고 그대로 보인다).

### 숫자 없는 글자

위 표의 글자마다 `${...}` 를 지우고, 이어서 숫자가 든 이름 여섯(`20일 평균`, `60일 평균`, `120일 평균`, `1차 목표`, `2차 목표`, `3차 목표`)을 지운 뒤, 남은 글자에 아래가 하나라도 있으면 어긋난 것이다.

1. 숫자로 읽히는 글자 (파이썬 `str.isnumeric()`, 한자는 뺀다). 전각 숫자 `２`, `①`, `½` 도 든다.
2. `%`, `％`, `‰`
3. 한글로 풀어 쓴 돈의 숫자: 금액, 수량, 비율, 배수, "절반", "N분의". "두 사건", "사흘"처럼 돈이 걸리지 않은 개수와 날수는 받는다.

```python
NAMES = re.compile(r"(?<![\d.,])(?:(?:20|60|120)일 평균|[123]차 목표)")
NUM = r"(?:[수몇]?[일이삼사오육칠팔구]?[십백천만억조][일이삼사오육칠팔구십백천만억조 ]*)"
KOREAN = re.compile(
    rf"(?<![가-힣]){NUM}(?:원|주|퍼센트|프로)(?![가-힣]*(?:문|식|주|그램|칙))"
    r"|(?<![가-힣])[일이삼사오육칠팔구십]+\s?(?:퍼센트|프로(?!그램))"
    rf"|(?<![가-힣])(?:한|두|세|네|다섯|여섯|일곱|여덟|아홉|열|{NUM})\s?배(?![가-힣]*당)"
    r"|절반|[이삼사오육칠팔구십]\s?분의"
)
```

- 걸려야 하는 보기: `202,000원`, `２０만`, `①번`, `½`, `3%`, `1120일 평균`, `4차 목표`, `20일`, `1.5배`, `이십만 원`, `수백만 원`, `천 주`, `삼 퍼센트`, `두 배`, `투입 금액의 절반`, `삼분의 일`
- 받아야 하는 보기: `20일 평균보다 높고`, `1차 목표까지`, `이 주식은`, `첫 매수만 주문합니다`, `두 사건의 영향`, `한 분기 영업이익보다`, `이 원칙대로`, `몇 배인지`, `프로그램이`

프롬프트에도 같은 규칙을 적는다: 쓸 수 있는 컴포넌트와 칸, 숫자가 든 이름 여섯, 한글로 풀어 쓰지 않는다는 것과 그 보기.

### 센 결과

2026-12-23. Claude Code CLI 2.1.354 헤드리스, `opus`, 도구와 설정 파일 없이. JSON 스키마는 `id` 와 `component` 만 요구하는 느슨한 것이라, 카탈로그는 프롬프트의 설명만으로 지킨 것이다. 종목과 값은 지어낸 것이고, 화면마다 자료 두 벌로 다섯 번씩 불렀다.

| 화면 | 횟수 | 카탈로그 위반 | 없는 경로·종류가 다른 경로 | 숫자 직접 쓰기 | 한글로 풀어 쓴 숫자 | 한 번에 걸린 시간 |
|---|---|---|---|---|---|---|
| 전략 설명 | 10 | 0 | 0 | 0 | 3번 (모두 "절반", 8곳) | 35~39초 |
| 매수 근거 거절 사유 | 10 | 0 | 0 | 0 | 0 | 18~26초 |
| 전략 설명, 한글 숫자를 막는 문장과 배수 경로를 더한 뒤 | 6 | 0 | 0 | 0 | 0 | 33~44초 |

모두 #159 가 정한 제한 시간(120초) 안이다. 위의 26번은 `--safe-mode` 대신 `--setting-sources "" --strict-mcp-config` 로 불렀고, #159 의 부르는 법(TRD 11장)으로 화면마다 한 번씩 더 불러 위반이 0 인 것을 보았다. 모델은 #170 이 정한다. `opus` 가 아니면 이 횟수를 그 모델로 다시 센다.

앞의 두 줄은 규칙 3을 프롬프트에 적기 전이다. 검사가 일하는지는 일부러 어긴 구성 11개로 보았고 모두 잡혔다.

### 이 검사가 잡지 못하는 것

- **이름과 경로가 어긋난 문장**: "손절가 `${/v/price/target1}`" 은 통과한다. 사람이 읽어 보니 첫 스무 번에는 없었다.
- **견주는 말**: "평균보다 모두 높습니다"가 사실인지는 보지 않는다.
- **조건을 줄인 말**: "손절가까지 내려가면 팝니다"처럼 장 마감·장 시작·장중의 구분이 빠진다. 규칙의 정확한 문장은 코드가 만드는 전략 원문이 보여 준다.

### 카탈로그에 더할 것 (#170)

- `formatString` 하나를 등록한다. 다른 서식 함수는 등록하지 않는다.
- 렌더러의 엄격 검사(`STRICT_VALIDATION`)는 없는 컴포넌트, 끊긴 연결, 닿지 않는 컴포넌트를 잡지만 `Heading`·`Note`·`StatGrid`·`Table` 의 없는 칸과 없는 경로는 잡지 않는다. 없는 경로는 화면에서 빈 글자가 된다.
- `Table` 의 `label` 은 화면 읽기 프로그램에만 들린다. 표 앞에 보이는 이름이 필요하다.
- `Text` 의 마크다운은 풀리지 않고 `**` 가 그대로 보인다. 프롬프트에 쓰지 말라고 적는다 (스무 번에는 없었다).
