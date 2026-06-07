"""L1×L3 우선순위 산정 (triage).  (/api/rank 의 로직)

이 파일의 역할: 선택한 L1·L3 조합을 무순서로 보여주지 않고, "이 L3에 영향이 큰 L1"부터
정렬한다. SPEC 후보 산정(window_1d)과는 분리된 triage 용도다.

방법(L3 item별):
  1. CatBoost regression: X=L1들(+time_since_pm context), target=defect_rate, weight=total_dies
  2. K-fold OOF SHAP contribution (in-sample 누수 방지)
  3. feature별 mean|SHAP| (영향도)  +  isotonic R²(SHAP 기여↔실제 불량, U자 보존)
  4. 기본 정렬 = mean|SHAP| 내림차순, isotonic R²는 "window 깔끔함" 보조 컬럼

주의: SHAP은 예측 기여이지 인과가 아니다. isotonic은 raw L1이 아니라 SHAP 기여에 적용해야
U자 window가 저평가되지 않는다.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from catboost import CatBoostRegressor, Pool
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import r2_score
from sklearn.model_selection import KFold

from . import _shared

CONTEXT_FEATURES = ["time_since_pm"]  # SPEC 대상은 아니지만 모델 설명력을 위한 context
SEED = 42


def rank_pairs(
    df: pd.DataFrame,
    l1_features: list[str],
    l3_items: list[str],
    min_wafer_count: int = 50,
) -> dict:
    """L3별 feature 랭킹과 global pair 리스트를 함께 반환한다."""
    # feature 이름 → 실제 컬럼명 (L1은 l1__ 접두사, context는 그대로)
    feat_to_col = {f: f"l1__{f}" for f in l1_features}
    feat_to_col.update({c: c for c in CONTEXT_FEATURES if c in df.columns})
    model_feats = list(feat_to_col.keys())
    by_l3: dict[str, list[dict]] = {}
    global_rows: list[dict] = []

    # 상관 높은 L1 그룹 표시용
    corr = _correlated_groups(df, l1_features)

    for l3 in l3_items:
        rows = _rank_one_l3(df, l1_features, model_feats, feat_to_col, l3, min_wafer_count, corr)
        rows.sort(key=lambda r: r["mean_abs_shap"], reverse=True)  # 영향도 우선
        for rank, r in enumerate(rows, start=1):
            r["rank"] = rank
        by_l3[l3] = rows
        global_rows.extend(rows)

    global_rows.sort(key=lambda r: r["mean_abs_shap"], reverse=True)
    return {"by_l3": by_l3, "global": global_rows}


def _rank_one_l3(df, l1_features, model_feats, feat_to_col, l3, min_wafer_count, corr) -> list[dict]:
    badcol, totcol = f"bad_dies__{l3}", f"total_dies__{l3}"
    model_cols = [feat_to_col[f] for f in model_feats]
    sub = df.dropna(subset=model_cols)
    sub = sub[sub[totcol] > 0]
    X = sub[model_cols].to_numpy(dtype=float)
    total = sub[totcol].to_numpy(dtype=float)
    y = sub[badcol].to_numpy(dtype=float) / total
    n = X.shape[0]
    baseline_ppm = _shared.defect_ppm(sub[badcol].sum(), total.sum())

    oof_shap = np.zeros((n, len(model_feats)))
    kf = KFold(n_splits=5, shuffle=True, random_state=SEED)
    for tr, te in kf.split(X):
        model = CatBoostRegressor(
            iterations=150, depth=4, learning_rate=0.1,
            loss_function="RMSE", random_seed=SEED, verbose=False,
        )
        model.fit(X[tr], y[tr], sample_weight=total[tr])
        # CatBoost 네이티브 TreeSHAP (마지막 컬럼=expected value 제외)
        shap_vals = model.get_feature_importance(Pool(X[te], y[te]), type="ShapValues")
        oof_shap[te] = shap_vals[:, :-1]

    rows = []
    for j, feat in enumerate(model_feats):
        if feat not in l1_features:  # context feature는 랭킹에서 제외
            continue
        phi = oof_shap[:, j]
        mean_abs = float(np.mean(np.abs(phi)))
        iso_r2 = _isotonic_r2(phi, y, total)
        flags = []
        if n < min_wafer_count:
            flags.append("low_sample")
        if feat in corr:
            flags.append(f"correlated_with:{','.join(corr[feat])}")
        rows.append({
            "l1_feature": feat,
            "l3_item": l3,
            "mean_abs_shap": round(mean_abs, 6),
            "isotonic_r2": round(iso_r2, 4),
            "sample_wafer_count": n,
            "total_dies_sum": int(total.sum()),
            "baseline_ppm": round(baseline_ppm, 1),
            "is_numeric_spec_candidate": True,
            "caution_flags": flags,
        })

    # 정규화 mean|SHAP| (해당 L3 내)
    mx = max((r["mean_abs_shap"] for r in rows), default=0.0)
    for r in rows:
        r["normalized_mean_abs_shap"] = round(r["mean_abs_shap"] / mx, 4) if mx > 0 else 0.0
    return rows


def _isotonic_r2(shap_contrib: np.ndarray, y: np.ndarray, weight: np.ndarray) -> float:
    """SHAP 기여(x) ↔ 실제 불량률(y) 사이 단조회귀의 가중 R². SHAP은 예측기여라 U자도 단조."""
    if np.allclose(shap_contrib, shap_contrib[0]):
        return 0.0
    iso = IsotonicRegression(increasing=True, out_of_bounds="clip")
    iso.fit(shap_contrib, y, sample_weight=weight)
    pred = iso.predict(shap_contrib)
    r2 = r2_score(y, pred, sample_weight=weight)
    return float(max(r2, 0.0))


def _correlated_groups(df: pd.DataFrame, l1_features: list[str], thresh: float = 0.8) -> dict:
    """|corr|>thresh 인 L1 쌍을 caution용으로 묶는다."""
    cols = [f"l1__{f}" for f in l1_features if f"l1__{f}" in df.columns]
    if len(cols) < 2:
        return {}
    c = df[cols].corr().abs()
    out: dict[str, list[str]] = {}
    for i, fi in enumerate(l1_features):
        partners = [
            l1_features[k] for k, fk in enumerate(l1_features)
            if k != i and c.iloc[i, k] > thresh
        ]
        if partners:
            out[fi] = partners
    return out
