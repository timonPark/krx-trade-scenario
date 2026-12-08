# backend

krx-trade-scenario 의 서버. 설계는 [../docs/TRD.md](../docs/TRD.md) 를 따른다.

```bash
uv sync
uv run alembic upgrade head          # 저장소가 떠 있어야 한다 (루트에서 docker compose up -d)
uv run krx-trade-scenario serve --reload
uv run pytest
uv run ruff check . && uv run ruff format --check .
```
