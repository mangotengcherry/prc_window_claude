"""1D Window 분석 — 단일 L1 vs 단일 L3.  (/api/analyze/single 의 로직)

이 파일의 역할: wafer DataFrame을 받아 (1) L1 구간별 불량률/CI/물량비, (2) Lower/Upper/pair
SPEC 후보와 생산손실↔불량률 trade-off, (3) 추천 후보를 계산하는 순수 함수.

입력은 DataFrame, 출력은 dict — 프레임워크 의존이 없어 REPL/테스트에서 바로 호출 가능하다.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import _shared


def analyze_single(
    df: pd.DataFrame,
    l1_feature: str,
    l3_item: str,
    bin_count: int = 10,
    min_wafer_count: int = 20,
    min_total_dies: int = 5000,
    max_allowed_loss_rate: float = 0.2,
    current_spec: dict | None = None,
) -> dict:
    """단일 L1×L3 window 분석 결과를 dict로 반환한다."""
    l1col = f"l1__{l1_feature}"
    badcol = f"bad_dies__{l3_item}"
    totcol = f"total_dies__{l3_item}"

    # 1) 분석 모집단: L1 계측 ∧ L3 테스트(total>0)된 wafer
    pop = df[[l1col, badcol, totcol]].dropna(subset=[l1col])
    pop = pop[pop[totcol] > 0]
    l1 = pop[l1col].to_numpy(dtype=float)
    bad = pop[badcol].to_numpy(dtype=float)
    tot = pop[totcol].to_numpy(dtype=float)

    if l1.size == 0:
        raise ValueError(f"no wafers for {l1_feature} x {l3_item}")

    baseline_ppm = _shared.defect_ppm(bad.sum(), tot.sum())
    total_wafers = l1.size

    # 2) 구간별 통계 (chart data)
    edges = _shared.equal_frequency_bin_edges(l1, bin_count)
    bin_idx = _shared.assign_bins(l1, edges)
    bins = []
    for b in range(edges.size - 1):
        m = bin_idx == b
        wc = int(m.sum())
        if wc == 0:
            continue
        b_bad, b_tot = bad[m].sum(), tot[m].sum()
        ci_lo, ci_hi = _shared.bootstrap_ppm_ci(bad[m], tot[m], seed=b)
        bins.append({
            "bin_index": b,
            "l1_low": float(edges[b]),
            "l1_high": float(edges[b + 1]),
            "l1_center": float((edges[b] + edges[b + 1]) / 2),
            "wafer_count": wc,
            "defect_ppm": round(_shared.defect_ppm(b_bad, b_tot), 1),
            "ci_low_ppm": round(ci_lo, 1),
            "ci_high_ppm": round(ci_hi, 1),
            "volume_share": round(wc / total_wafers, 4),
        })

    # 3) Trade-off: 후보 한계 sweep (lower-only / upper-only)
    candidate_levels = np.unique(np.quantile(l1, np.linspace(0.05, 0.95, 19)))

    def eval_pass(mask: np.ndarray) -> dict:
        pass_w = int(mask.sum())
        production_loss = 1.0 - pass_w / total_wafers
        res_ppm = _shared.defect_ppm(bad[mask].sum(), tot[mask].sum()) if pass_w else 0.0
        return {
            "pass_wafer_count": pass_w,
            "production_loss": round(production_loss, 4),
            "residual_ppm": round(res_ppm, 1),
            "ppm_improvement": round(baseline_ppm - res_ppm, 1),
        }

    tradeoff = []
    for c in candidate_levels:
        for kind, mask in (("lower", l1 >= c), ("upper", l1 <= c)):
            pt = eval_pass(mask)
            pt.update({"threshold_type": kind, "threshold": round(float(c), 3)})
            tradeoff.append(pt)

    # 4) 추천 (L,U) pair: guardrail 만족 후보 중 잔여 ppm 최소
    recommended = _recommend_pair(
        l1, bad, tot, candidate_levels, baseline_ppm, total_wafers,
        min_wafer_count, min_total_dies, max_allowed_loss_rate,
    )

    # 5) 현재 SPEC 비교(있으면)
    current = None
    if current_spec:
        lo = current_spec.get("lower")
        up = current_spec.get("upper")
        mask = np.ones_like(l1, dtype=bool)
        if lo is not None:
            mask &= l1 >= lo
        if up is not None:
            mask &= l1 <= up
        current = eval_pass(mask)
        current.update({"lower": lo, "upper": up, "target": current_spec.get("target")})

    return {
        "l1_feature": l1_feature,
        "l3_item": l3_item,
        "population_wafers": total_wafers,
        "baseline_ppm": round(baseline_ppm, 1),
        "bins": bins,
        "tradeoff": tradeoff,
        "recommended": recommended,
        "current_spec": current,
    }


def _recommend_pair(
    l1, bad, tot, levels, baseline_ppm, total_wafers,
    min_wafer_count, min_total_dies, max_loss,
) -> dict | None:
    """guardrail(생산손실/표본)을 만족하는 (lower, upper) 후보 중 잔여 ppm 최소를 고른다.

    U자/L자 모두를 포괄하도록 lower-only(upper=max), upper-only(lower=min), 양측을 모두 탐색.
    """
    lo_candidates = [None, *levels]
    up_candidates = [None, *levels]
    best = None
    for lo in lo_candidates:
        for up in up_candidates:
            if lo is not None and up is not None and lo >= up:
                continue
            mask = np.ones_like(l1, dtype=bool)
            if lo is not None:
                mask &= l1 >= lo
            if up is not None:
                mask &= l1 <= up
            pass_w = int(mask.sum())
            pass_dies = float(tot[mask].sum())
            production_loss = 1.0 - pass_w / total_wafers
            if pass_w < min_wafer_count or pass_dies < min_total_dies:
                continue
            if production_loss > max_loss:
                continue
            res_ppm = _shared.defect_ppm(bad[mask].sum(), pass_dies)
            cand = {
                "lower": None if lo is None else round(float(lo), 3),
                "upper": None if up is None else round(float(up), 3),
                "target": round(_shared.weighted_median(l1[mask], tot[mask]), 3),
                "pass_wafer_count": pass_w,
                "production_loss": round(production_loss, 4),
                "residual_ppm": round(res_ppm, 1),
                "ppm_improvement": round(baseline_ppm - res_ppm, 1),
            }
            # 잔여 ppm 최소 → 동률이면 생산손실 작은 쪽
            key = (res_ppm, production_loss)
            if best is None or key < best[0]:
                best = (key, cand)
    return best[1] if best else None
