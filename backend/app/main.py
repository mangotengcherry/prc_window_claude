"""앱 진입점 — 여기서부터 읽으세요.

FastAPI 앱을 만들고, CORS(Vue 개발서버 허용)를 켜고, api.py의 라우터를 등록한다.
실행:  uvicorn app.main:app --reload   (그 뒤 http://localhost:8000/docs 에서 클릭 테스트)
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .api import router

app = FastAPI(title="Process Window 분석 (Claude ver)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.FRONTEND_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "data_source": config.DATA_SOURCE}
