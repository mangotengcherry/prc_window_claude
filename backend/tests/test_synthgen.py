"""합성 데이터가 계약대로 생성되고, 정답 패턴이 실제로 주입됐는지 확인."""

import numpy as np

from app import synthgen


def test_required_columns_exist():
    df = synthgen.generate(n_wafers_per_product=200)
    for feat in synthgen.L1_FEATURES:
        assert f"l1__{feat}" in df.columns
    for item in synthgen.L3_ITEMS:
        assert f"bad_dies__{item}" in df.columns
        assert f"total_dies__{item}" in df.columns
    # 제품 내 wafer당 칩 수 동일 (현업 확정)
    assert df["total_dies__l3_x"].nunique() == 1


def test_u_shape_injected_for_l3x():
    """l3_x: cd_a 중심(45)의 불량률이 가장자리보다 낮아야 한다(U자)."""
    df = synthgen.generate()
    cd = df["l1__cd_a"].to_numpy()
    rate = df["bad_dies__l3_x"].to_numpy() / df["total_dies__l3_x"].to_numpy()
    center = rate[np.abs(cd - 45) < 1].mean()
    edge = rate[np.abs(cd - 45) > 6].mean()
    assert center < edge


def test_upper_shape_injected_for_l3y():
    """l3_y: thk_b 임계(104) 초과 구간 불량률이 그 이하보다 높아야 한다(L자)."""
    df = synthgen.generate()
    thk = df["l1__thk_b"].to_numpy()
    rate = df["bad_dies__l3_y"].to_numpy() / df["total_dies__l3_y"].to_numpy()
    assert rate[thk > 108].mean() > rate[thk < 100].mean()
