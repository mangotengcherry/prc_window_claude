"""1D Window 분석이 주입된 정답 SPEC을 복원하는지 검증."""

from app import synthgen
from app.analysis import window_1d

DF = synthgen.generate()


def test_u_shape_recovers_center_target():
    """l3_x(U자): 추천이 양측 한계를 갖고 Target이 중심 45 근처여야 한다."""
    r = window_1d.analyze_single(DF, "cd_a", "l3_x")
    rec = r["recommended"]
    assert rec is not None
    assert rec["lower"] is not None and rec["upper"] is not None
    assert 42.0 < rec["target"] < 48.0
    assert rec["residual_ppm"] < r["baseline_ppm"]  # 불량 개선


def test_l_shape_recovers_upper_only():
    """l3_y(L자/상한): 추천이 upper만 갖고 lower는 없어야(저 thk는 양호) 한다."""
    r = window_1d.analyze_single(DF, "thk_b", "l3_y")
    rec = r["recommended"]
    assert rec is not None
    assert rec["upper"] is not None
    assert rec["lower"] is None
    assert rec["ppm_improvement"] > 0


def test_bins_have_ci_and_min_ppm_near_center():
    """구간별 CI가 채워지고, 최소 불량 구간이 중심 근처여야 한다."""
    r = window_1d.analyze_single(DF, "cd_a", "l3_x")
    assert len(r["bins"]) >= 5
    for b in r["bins"]:
        assert b["ci_low_ppm"] <= b["defect_ppm"] <= b["ci_high_ppm"]
    min_bin = min(r["bins"], key=lambda b: b["defect_ppm"])
    assert 41.0 < min_bin["l1_center"] < 49.0


def test_guardrail_blocks_excessive_loss():
    """max_allowed_loss_rate가 빡빡하면 추천 생산손실이 그 한도 이내여야 한다."""
    r = window_1d.analyze_single(DF, "cd_a", "l3_x", max_allowed_loss_rate=0.1)
    rec = r["recommended"]
    assert rec is None or rec["production_loss"] <= 0.1
