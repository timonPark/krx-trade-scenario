# #98 전략 기본 안을 요구사항과 설계 문서에 반영

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/98 |
| 브랜치 | issue/98-strategy-basis-docs |
| 이슈 카테고리 |  |
| 시작 시간 | 2026-12-15 11:18 |
| 완료 시간 |  |
| PR |  |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|

## 이력

### 2026-12-15 11:18 before 1~5. 이슈 읽기 · 브랜치 · 기록 · 진행 표시

이슈 #98 (마일스톤 M3, 라벨 DOCS, 에픽 #11). 막는 이슈 없음. 사용자가 "이것부터 수정하고 오세요"라고 해 등록하고 바로 처리한다. 원래 브랜치 main. 작업 폴더에는 이 이슈에서 넣을 `docs/strategy/` (기본 안 1판·2판, Codex·Gemini 검토)만 커밋되지 않은 채 있었고, 그대로 브랜치로 가져왔다. main 최신에서 issue/98-strategy-basis-docs 를 만들었다. #98 과 에픽 #11 을 in-progress 로 표시했다.

### 2026-12-15 11:25 DOCS 1. 문서 작성

- REQUIREMENTS: 2장 "전략은 AI 가 쓴다"를 기본 안으로 바꾸고, 계획 손실 3%·검증 전 실제 주문 금지를 더했다 (사용자가 정함, 2026-12-15). 3장 흐름 3번, 4장 중단 사유, 6장 조건의 종류·AI 의 역할·전략의 숫자(새)·작성 가능 판정 기준·전략이 반드시 갖는 것·진입 기한(새)·기간, 7장 머리말.
- TRD: 1장 원칙 1, 3장 writer·strategy 역할, 5장 선행 규칙(여러 개), 조건(초과·미만, 손절 가격 − N원, 전년 같은 분기, 이익의 현금 전환, 규칙 실행일부터 N거래일)·행동(올리기만, 전략 중단), AI 와 JSON 문단, 옮김표 5·6·8번, 11장 미확인 둘(5년치 일봉, 호가 단위), 12장 3.5 단계와 7 의 관문.
- workflow.md: 작성기·확인기 역할, 상태도의 작성·중단, 전이 3·13·14행.
- GLOSSARY: 기본 안, 변동 폭, 고점, 진입 범위, 손익비, 계획 손실, 진입 기한. 중단의 정의.
- README: 마일스톤 표(아홉), 동작 3번, AI 의 역할. 워크플로우 README·CLAUDE.md: 마일스톤 아홉, M7 관문.
- docs/strategy/: 기본 안 1판·2판, Codex·Gemini 검토 문서를 넣었다. 2판 머리말에 반영한 곳을 적었다.
- 마일스톤: #9 `M3.5 과거 자료 검증` 을 만들고, M3·M4·M7 설명을 고쳤다.
- 에픽: #11 을 고친 M3 초안(기본 안 계산·사도 되는 종목 판정·기본 안 시나리오 포함)으로, #12 를 코드의 계산 + AI 의 설명으로, #13 기간 줄, #14 테스트 줄을 고쳤다.
- 확인: `grep -E "AI 가 (전략|숫자|단계별|구간)|AI 에게 (한 번 )?다시|AI 는 이 구조|매수 전에 기간|매수 없이 기간|기간이 지나면 중단"` 이 REQUIREMENTS·TRD·workflow·GLOSSARY·README·CLAUDE.md 에서 0건.

### 2026-12-15 11:25 after 1. 테스트·검사 통과

- backend: `uv run pytest` → 374 passed, `ruff check` → All checks passed!, `ruff format --check` → 81 files already formatted, `check_function_length.py` → 통과.
- frontend: `npm test` → 99 passed, `npm run lint` → 통과, `npm run build` → built, `npm run check:api` → api-types.gen.ts 가 지금의 백엔드와 같다.
