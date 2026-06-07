"""정답(ground-truth) window를 주입한 합성 wafer 데이터 생성기.

이 파일의 역할: 사내 DB 없이도 분석 로직을 검증할 수 있도록, "정답을 아는" wafer-level
wide table을 만든다. 각 L3 불량 패턴의 최적 SPEC을 미리 알고 있으므로(GROUND_TRUTH),
테스트가 "알고리즘이 그 정답을 복원하는가"를 확인할 수 있다.

데이터 단위: wafer 1장 = 1행 (현업 확정: L1=site 평균 선집계, L3=wafer-level bad/total 비율,
제품 내 wafer당 칩 수 동일).

주의: 불량률 수치는 구조(U자/L자/교호작용)가 눈에 보이도록 잡은 *예시값*이며 실제 ppm 수준과
다르다. 구조 검증용이다.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# 정답: 각 L3가 어떤 L1에 의해 어떤 모양으로 결정되는지 (테스트가 복원을 확인하는 기준)
GROUND_TRUTH = {
    "l3_x": {"driver": "cd_a", "shape": "U", "optimum": 45.0},          # U자: 중심 45 최소
    "l3_y": {"driver": "thk_b", "shape": "upper", "threshold": 104.0},  # L자: 104 초과 시 급증
    "l3_z": {"drivers": ["cd_a", "ovl_c"], "shape": "interaction"},     # 교호작용
}

L1_FEATURES = ["cd_a", "thk_b", "ovl_c"]
L3_ITEMS = ["l3_x", "l3_y", "l3_z"]

# 현재 SPEC (현업 DB 대신 가상 생성) — feature별 (lower, upper, target)
CURRENT_SPECS = {
    "cd_a": (40.0, 50.0, 45.0),
    "thk_b": (None, 103.0, 100.0),
    "ovl_c": (-8.0, 8.0, 0.0),
}

PRODUCTS = ["P1", "P2"]
TOTAL_DIES_PER_WAFER = 1500  # 제품 내 동일 (현업 확정)


def _relu(x: np.ndarray) -> np.ndarray:
    return np.maximum(x, 0.0)


def generate(n_wafers_per_product: int = 1200, seed: int = 42) -> pd.DataFrame:
    """정답 window가 주입된 wafer-level wide DataFrame을 생성한다."""
    rng = np.random.default_rng(seed)
    frames = []

    for p_idx, product in enumerate(PRODUCTS):
        n = n_wafers_per_product
        # --- L1 측정값 (wafer당 1개, site 평균이라고 가정) ---
        cd_a = rng.normal(45.0, 3.0, n)
        thk_b = rng.normal(100.0, 8.0, n)
        ovl_c = rng.normal(0.0, 5.0, n)
        time_since_pm = rng.uniform(0.0, 100.0, n)  # PM 이후 경과시간(연속 feature)

        # --- 불량 확률(정답 패턴 주입) ---
        # l3_x: cd_a U자(중심 45) + PM 초반(12h 미만) 가중
        p_x = 0.004 + 0.0009 * (cd_a - 45.0) ** 2
        p_x += 0.02 * _relu(12.0 - time_since_pm) / 12.0
        # l3_y: thk_b 상한 L자(104 초과 시 급증)
        p_y = 0.003 + 0.0015 * _relu(thk_b - 104.0) ** 2
        # l3_z: cd_a × ovl_c 교호작용 (ovl 높으면 cd 허용 상한이 낮아짐)
        effective = cd_a + 0.6 * ovl_c
        p_z = 0.003 + 0.0008 * _relu(effective - 46.0) ** 2

        # 제품별 약한 baseline 차이
        prod_bias = 0.001 * p_idx
        probs = {
            "l3_x": np.clip(p_x + prod_bias, 0.0, 0.5),
            "l3_y": np.clip(p_y + prod_bias, 0.0, 0.5),
            "l3_z": np.clip(p_z + prod_bias, 0.0, 0.5),
        }

        data = {
            "product_id": product,
            "wafer_id": [f"{product}-W{i:05d}" for i in range(n)],
            "lot_id": [f"{product}-L{i // 25:04d}" for i in range(n)],
            "measure_time": pd.Timestamp("2026-01-01") + pd.to_timedelta(rng.integers(0, 120, n), unit="D"),
            "test_time": pd.Timestamp("2026-01-03") + pd.to_timedelta(rng.integers(0, 120, n), unit="D"),
            "process_step": rng.choice(["ETCH", "PHOTO"], n),
            "equipment_id": rng.choice(["EQA", "EQB", "EQC"], n),
            "path_id": rng.choice(["PATH1", "PATH2"], n),
            "customer_id": rng.choice(["CUST_A", "CUST_B"], n),
            "time_since_pm": time_since_pm,
            "l1__cd_a": cd_a,
            "l1__thk_b": thk_b,
            "l1__ovl_c": ovl_c,
        }
        for item in L3_ITEMS:
            total = np.full(n, TOTAL_DIES_PER_WAFER, dtype=int)
            bad = rng.binomial(total, probs[item])
            data[f"bad_dies__{item}"] = bad
            data[f"total_dies__{item}"] = total
        # 현재 SPEC (제품 내 동일 상수 컬럼)
        for feat, (lo, up, tg) in CURRENT_SPECS.items():
            data[f"current_lower_spec__{feat}"] = lo
            data[f"current_upper_spec__{feat}"] = up
            data[f"current_target_spec__{feat}"] = tg

        frames.append(pd.DataFrame(data))

    return pd.concat(frames, ignore_index=True)


if __name__ == "__main__":  # 빠른 수동 확인 / parquet 저장
    df = generate()
    out = __file__.replace("app/synthgen.py", "sample_data/synthetic_wafer.parquet")
    df.to_parquet(out, index=False)
    print(f"generated {len(df)} wafers -> {out}")
    print(df.filter(regex="l1__|bad_dies__").describe().round(3))
