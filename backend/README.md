# backend

krx-trade-scenario 의 서버. 설계는 [../docs/TRD.md](../docs/TRD.md) 를 따른다.

```bash
uv sync
uv run alembic upgrade head          # 저장소가 떠 있어야 한다 (루트에서 docker compose up -d)
uv run krx-trade-scenario serve --reload
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

## 화면용 API 타입

화면은 API 의 요청·응답 타입을 손으로 적지 않고, 이 서버의 OpenAPI 문서에서 만들어 낸 `frontend/src/api-types.gen.ts` 를 쓴다. 서버와 저장소를 띄우지 않고도 돈다.

```bash
uv run krx-trade-scenario openapi     # OpenAPI 문서를 JSON 으로 출력한다
cd ../frontend
npm run gen:api                      # API 를 더하거나 고친 뒤: 타입 파일을 다시 만든다
npm run check:api                    # 타입 파일이 지금의 서버와 같은지 본다 (다르면 실패)
```

`frontend/scripts/api-types/` 는 타입을 만드는 도구(openapi-typescript)를 따로 설치하는 곳이다. 이 도구가 TypeScript 5 의 API 를 쓰는데 화면은 TypeScript 7 을 쓰므로 의존성을 나눴다. `frontend` 에서 `npm ci` 를 하면 함께 설치된다.

