"""2D 교호작용 탐색 — 두 L1 vs L3.  (/api/analyze/interaction 의 로직)

이 파일의 역할: 두 L1을 X/Y로 binning한 격자에서 cell별 불량률(ppm)을 계산해 heatmap data를
만든다. MVP에서는 자동 SPEC 추천을 하지 않고 위험/양호 구간을 *탐색*만 한다.
표본 부족 cell은 unreliable로 표시해 의사결정 근거처럼 보이지 않게 한다.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import _shared


def analyze_interaction(
    df: pd.DataFrame,
    l1_feature_x: str,
    l1_feature_y: str,
    l3_item: str,
    x_bin_count: int = 8,
    y_bin_count: int = 8,
    min_wafer_count: int = 10,
) -> dict:
    """2D 격자 heatmap data를 dict로 반환한다."""
    xcol, ycol = f"l1__{l1_feature_x}", f"l1__{l1_feature_y}"
    badcol, totcol = f"bad_dies__{l3_item}", f"total_dies__{l3_item}"

    pop = df.dropna(subset=[xcol, ycol])
    pop = pop[pop[totcol] > 0]
    if pop.empty:
        raise ValueError("no wafers for interaction analysis")

    x = pop[xcol].to_numpy(dtype=float)
    y = pop[ycol].to_numpy(dtype=float)
    bad = pop[badcol].to_numpy(dtype=float)
    tot = pop[totcol].to_numpy(dtype=float)
    total_wafers = x.size

    x_edges = _shared.equal_frequency_bin_edges(x, x_bin_count)
    y_edges = _shared.equal_frequency_bin_edges(y, y_bin_count)
    xi = _shared.assign_bins(x, x_edges)
    yi = _shared.assign_bins(y, y_edges)

    cells = []
    for bx in range(x_edges.size - 1):
        for by in range(y_edges.size - 1):
            m = (xi == bx) & (yi == by)
            wc = int(m.sum())
            if wc == 0:
                continue
            cells.append({
                "x_index": bx,
                "y_index": by,
                "x_center": round(float((x_edges[bx] + x_edges[bx + 1]) / 2), 3),
                "y_center": round(float((y_edges[by] + y_edges[by + 1]) / 2), 3),
                "wafer_count": wc,
                "defect_ppm": round(_shared.defect_ppm(bad[m].sum(), tot[m].sum()), 1),
                "volume_share": round(wc / total_wafers, 4),
                "unreliable": wc < min_wafer_count,
            })

    return {
        "l1_feature_x": l1_feature_x,
        "l1_feature_y": l1_feature_y,
        "l3_item": l3_item,
        "x_edges": [round(float(e), 3) for e in x_edges],
        "y_edges": [round(float(e), 3) for e in y_edges],
        "population_wafers": total_wafers,
        "cells": cells,
    }
