"""API 계약(요청/응답 모델) 한 곳 = 데이터 모양의 문서.

FastAPI가 이 모델로 /docs(Swagger)를 자동 생성하므로, 브라우저에서 클릭만으로 API를 테스트할
수 있다. 프론트의 types.ts 가 이 파일과 1:1로 대응한다.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

# ---- 요청 모델 (엄격히 정의 → /docs 입력폼과 검증에 사용) ----


class AnalyzeSingleRequest(BaseModel):
    product_id: str | None = None
    l1_feature: str
    l3_item: str
    filters: dict[str, list[str]] = Field(default_factory=dict)
    bin_count: int = 10
    min_wafer_count: int = 20
    min_total_dies: int = 5000
    max_allowed_loss_rate: float = 0.2


class RankRequest(BaseModel):
    product_id: str | None = None
    l1_features: list[str]
    l3_items: list[str]
    filters: dict[str, list[str]] = Field(default_factory=dict)
    min_wafer_count: int = 50


class AnalyzeInteractionRequest(BaseModel):
    product_id: str | None = None
    l1_feature_x: str
    l1_feature_y: str
    l3_item: str
    filters: dict[str, list[str]] = Field(default_factory=dict)
    x_bin_count: int = 8
    y_bin_count: int = 8
    min_wafer_count: int = 10


# ---- 응답 모델 (핵심 필드만 명시; 분석 결과 dict는 그대로 직렬화) ----
# 응답 구조는 각 analysis 모듈 docstring과 /docs 예시로 확인할 수 있다.
