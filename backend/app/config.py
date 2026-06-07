"""설정 한 곳.  DATA_SOURCE 로 데이터 출처를 바꾼다(synthetic ↔ db).

환경변수로 덮어쓸 수 있다:  DATA_SOURCE=db uvicorn app.main:app
"""

from __future__ import annotations

import os

# "synthetic" = 정답 주입 합성 데이터(현재), "db" = 사내 DB(추후 DBRepository 구현)
DATA_SOURCE = os.environ.get("DATA_SOURCE", "synthetic")

# Vue 개발 서버 origin (CORS 허용용)
FRONTEND_ORIGINS = os.environ.get(
    "FRONTEND_ORIGINS", "http://localhost:5175,http://127.0.0.1:5175"
).split(",")
