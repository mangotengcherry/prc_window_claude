"""분석 공용 primitive (binning, ppm, bootstrap CI).

이 파일의 역할: window_1d / interaction_2d / ranking 이 공통으로 쓰는 작은 순수 함수 모음.
밑줄(_) 접두사는 "내부 공용 도우미"라는 관례.

핵심 정의(현업 확정):
- 불량률(ppm)  = sum(bad_dies) / sum(total_dies) * 1e6   (die 분모)
- 생산손실      = SPEC 밖으로 빠지는 wafer 비율           (wafer 분모)
- 신뢰구간(CI)  = bin 내 wafer를 다시 뽑는 bootstrap        (wafer 단위 불확실성)
"""

from __future__ import annotations

import numpy as np

PPM = 1_000_000.0


def defect_ppm(bad: float, total: float) -> float:
    """die 분모 불량률(ppm). total<=0이면 0 반환."""
    return (bad / total * PPM) if total > 0 else 0.0


def equal_frequency_bin_edges(values: np.ndarray, bin_count: int) -> np.ndarray:
    """등-빈도(quantile) 구간 경계. 중복 값이 많으면 경계 수가 줄 수 있다."""
    qs = np.linspace(0.0, 1.0, bin_count + 1)
    edges = np.unique(np.quantile(values, qs))
    # 경계가 2개 미만이면 분석 불가 → 최소한의 폭을 부여
    if edges.size < 2:
        v = float(values[0]) if values.size else 0.0
        edges = np.array([v - 0.5, v + 0.5])
    return edges


def assign_bins(values: np.ndarray, edges: np.ndarray) -> np.ndarray:
    """각 값이 속한 bin index(0..len(edges)-2). 마지막 경계는 포함."""
    idx = np.digitize(values, edges[1:-1], right=False)
    return idx


def bootstrap_ppm_ci(
    bad: np.ndarray,
    total: np.ndarray,
    n_boot: int = 500,
    alpha: float = 0.05,
    seed: int = 0,
) -> tuple[float, float]:
    """wafer 재표집 bootstrap으로 ppm의 (low, high) 신뢰구간을 구한다.

    die-level 이항(Wilson)은 intra-wafer 상관으로 불확실성을 과소평가하므로,
    wafer를 단위로 재표집한다. wafer 수가 적으면 CI가 넓게 나온다(정상).
    """
    bad = np.asarray(bad, dtype=float)
    total = np.asarray(total, dtype=float)
    n = bad.size
    if n == 0 or total.sum() <= 0:
        return (0.0, 0.0)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))  # 각 행 = 한 번의 재표집(복원추출)
    boot_bad = bad[idx].sum(axis=1)
    boot_total = total[idx].sum(axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        boot_ppm = np.where(boot_total > 0, boot_bad / boot_total * PPM, 0.0)
    lo = float(np.quantile(boot_ppm, alpha / 2))
    hi = float(np.quantile(boot_ppm, 1 - alpha / 2))
    return (lo, hi)


def weighted_median(values: np.ndarray, weights: np.ndarray) -> float:
    """가중 중앙값 (Target SPEC 기본 정의: 통과 wafer l1 값의 가중 median)."""
    values = np.asarray(values, dtype=float)
    weights = np.asarray(weights, dtype=float)
    order = np.argsort(values)
    v, w = values[order], weights[order]
    cum = np.cumsum(w)
    if cum[-1] <= 0:
        return float(np.median(values)) if values.size else 0.0
    cutoff = cum[-1] / 2.0
    return float(v[np.searchsorted(cum, cutoff)])
