"""모든 endpoint 한 파일 — API 전체를 한눈에.

각 handler는 얇다: 요청 받기 → repository로 데이터 로드 → analysis 순수함수 1개 호출 → 반환.
모든 endpoint가 같은 모양이라, 패턴 하나만 익히면 새 기능도 그대로 복제할 수 있다.

  GET  /api/catalog             선택 화면 메타
  POST /api/analyze/single      1D Window 분석
  POST /api/rank                L1×L3 우선순위 (CatBoost+SHAP)
  POST /api/analyze/interaction 2D 교호작용 heatmap
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from . import config, schemas
from .analysis import interaction_2d, ranking, window_1d
from .repository import get_repository

router = APIRouter(prefix="/api")


def _repo():
    return get_repository(config.DATA_SOURCE)


@router.get("/catalog")
def get_catalog() -> dict:
    """제품/L1/L3/필터값/현 SPEC 목록 (선택 화면 채우기용)."""
    return _repo().get_catalog()


@router.post("/analyze/single")
def analyze_single(req: schemas.AnalyzeSingleRequest) -> dict:
    """단일 L1×L3의 1D Window 분석 (구간별 ppm/CI, trade-off, 추천 SPEC)."""
    repo = _repo()
    df = repo.load_wafer_frame({"product_id": req.product_id, "filters": req.filters})
    current_spec = repo.get_catalog()["current_specs"].get(req.l1_feature)
    try:
        return window_1d.analyze_single(
            df,
            l1_feature=req.l1_feature,
            l3_item=req.l3_item,
            bin_count=req.bin_count,
            min_wafer_count=req.min_wafer_count,
            min_total_dies=req.min_total_dies,
            max_allowed_loss_rate=req.max_allowed_loss_rate,
            current_spec=current_spec,
        )
    except (ValueError, KeyError) as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/rank")
def rank(req: schemas.RankRequest) -> dict:
    """선택한 L1×L3 조합을 L3별 영향도(mean|SHAP|) 순으로 정렬 (triage)."""
    repo = _repo()
    df = repo.load_wafer_frame({"product_id": req.product_id, "filters": req.filters})
    try:
        return ranking.rank_pairs(
            df,
            l1_features=req.l1_features,
            l3_items=req.l3_items,
            min_wafer_count=req.min_wafer_count,
        )
    except (ValueError, KeyError) as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/analyze/interaction")
def analyze_interaction(req: schemas.AnalyzeInteractionRequest) -> dict:
    """두 L1 × L3의 2D 교호작용 heatmap (탐색 전용, 자동 SPEC 추천 없음)."""
    repo = _repo()
    df = repo.load_wafer_frame({"product_id": req.product_id, "filters": req.filters})
    try:
        return interaction_2d.analyze_interaction(
            df,
            l1_feature_x=req.l1_feature_x,
            l1_feature_y=req.l1_feature_y,
            l3_item=req.l3_item,
            x_bin_count=req.x_bin_count,
            y_bin_count=req.y_bin_count,
            min_wafer_count=req.min_wafer_count,
        )
    except (ValueError, KeyError) as e:
        raise HTTPException(status_code=400, detail=str(e))
