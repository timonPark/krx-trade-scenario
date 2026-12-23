"""API 가 받는 종목코드. 숫자와 영문 6자리이고 소문자는 대문자로 바꾼다 (docs/naver-api.md 8절)."""

from typing import Annotated

from pydantic import AfterValidator, Field

# 모양을 먼저 본다. 대문자로 먼저 바꾸면 "ß" 가 "SS" 로 늘어나 5글자도 통과한다.
StockCode = Annotated[str, Field(pattern=r"^[0-9A-Za-z]{6}$"), AfterValidator(str.upper)]
