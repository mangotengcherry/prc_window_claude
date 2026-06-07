"""2D 교호작용 heatmap이 주입된 cd_a×ovl_c 교호작용을 드러내는지 검증."""

from app import synthgen
from app.analysis import interaction_2d

DF = synthgen.generate()


def test_cells_and_edges_present():
    r = interaction_2d.analyze_interaction(DF, "cd_a", "ovl_c", "l3_z")
    assert len(r["cells"]) > 0
    assert len(r["x_edges"]) >= 2 and len(r["y_edges"]) >= 2
    for c in r["cells"]:
        assert "defect_ppm" in c and "unreliable" in c


def test_interaction_high_cd_worse_at_high_ovl():
    """교호작용: cd가 높을 때, ovl이 높은 cell의 불량이 ovl 낮은 cell보다 커야 한다."""
    r = interaction_2d.analyze_interaction(DF, "cd_a", "ovl_c", "l3_z", x_bin_count=4, y_bin_count=4)
    max_xi = max(c["x_index"] for c in r["cells"])  # 가장 높은 cd 열
    max_yi = max(c["y_index"] for c in r["cells"])  # 가장 높은 ovl 행
    min_yi = min(c["y_index"] for c in r["cells"])
    high_cd = [c for c in r["cells"] if c["x_index"] == max_xi]
    high_cd_high_ovl = next(c for c in high_cd if c["y_index"] == max_yi)
    high_cd_low_ovl = next(c for c in high_cd if c["y_index"] == min_yi)
    assert high_cd_high_ovl["defect_ppm"] > high_cd_low_ovl["defect_ppm"]


def test_unreliable_flag_for_small_cells():
    r = interaction_2d.analyze_interaction(DF, "cd_a", "ovl_c", "l3_z", min_wafer_count=10_000)
    assert all(c["unreliable"] for c in r["cells"])  # 임계 매우 높이면 전부 unreliable
