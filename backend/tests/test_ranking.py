"""우선순위 랭킹이 정답 driver를 상위로 올리는지 검증."""

from app import synthgen
from app.analysis import ranking

DF = synthgen.generate()
L1 = ["cd_a", "thk_b", "ovl_c"]
L3 = ["l3_x", "l3_y", "l3_z"]


def test_l3x_top_driver_is_cd_a():
    """l3_x는 cd_a가 driver(U자) → cd_a가 1위여야 한다."""
    out = ranking.rank_pairs(DF, L1, L3)
    top = out["by_l3"]["l3_x"][0]
    assert top["l1_feature"] == "cd_a"


def test_l3y_top_driver_is_thk_b():
    """l3_y는 thk_b가 driver(L자) → thk_b가 1위여야 한다."""
    out = ranking.rank_pairs(DF, L1, L3)
    top = out["by_l3"]["l3_y"][0]
    assert top["l1_feature"] == "thk_b"


def test_rows_have_both_metrics_and_rank():
    out = ranking.rank_pairs(DF, L1, L3)
    rows = out["by_l3"]["l3_x"]
    assert rows[0]["rank"] == 1
    for r in rows:
        assert "mean_abs_shap" in r and "isotonic_r2" in r  # 두 지표 병기
        assert r["is_numeric_spec_candidate"] is True
    # 영향도 내림차순 정렬
    shaps = [r["mean_abs_shap"] for r in rows]
    assert shaps == sorted(shaps, reverse=True)


def test_global_list_present():
    out = ranking.rank_pairs(DF, L1, L3)
    assert len(out["global"]) == len(L1) * len(L3)
