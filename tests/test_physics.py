"""Unit tests for the gravitational motion physics engines and milestone stepping."""

from __future__ import annotations

import math

import pytest

from app.physics import (
    FreeFallModel,
    HorizontalThrowModel,
    MotionType,
    ObliqueThrowModel,
    SimulationParams,
    VerticalDirection,
    VerticalThrowModel,
    get_model,
)


def test_free_fall_exact_values() -> None:
    model = FreeFallModel()
    p = model.default_params()  # h0=80, g=10
    s = model.summary(p)
    assert math.isclose(s.t_flight, 4.0, rel_tol=1e-9)
    assert math.isclose(s.v_impact, 40.0, rel_tol=1e-9)
    assert s.t_peak is None

    mid = model.state_at(p, 2.0)
    assert math.isclose(mid.h, 60.0, rel_tol=1e-9)
    assert math.isclose(mid.vy, -20.0, rel_tol=1e-9)

    end = model.state_at(p, s.t_flight)
    assert end.at_impact
    assert math.isclose(end.h, 0.0, abs_tol=1e-9)


def test_vertical_throw_upward_and_downward() -> None:
    model = VerticalThrowModel()
    # Ground-level upward throw
    p_up = model.default_params()  # v0=30, h0=0, g=10
    s_up = model.summary(p_up)
    assert math.isclose(s_up.t_peak or 0.0, 3.0, rel_tol=1e-9)
    assert math.isclose(s_up.t_flight, 6.0, rel_tol=1e-9)
    assert math.isclose(s_up.h_max, 45.0, rel_tol=1e-9)

    peak_st = model.state_at(p_up, 3.0)
    assert peak_st.at_peak
    assert math.isclose(peak_st.vy, 0.0, abs_tol=1e-9)
    assert math.isclose(peak_st.h, 45.0, rel_tol=1e-9)

    # Upward from elevated height h0 = 40 m
    p_elev = SimulationParams(
        motion_type=MotionType.VERTICAL_THROW,
        h0=40.0,
        v0=30.0,
        g=10.0,
        direction=VerticalDirection.UPWARD,
    )
    s_elev = model.summary(p_elev)
    assert math.isclose(s_elev.h_max, 85.0, rel_tol=1e-9)
    expected_t = (30.0 + math.sqrt(900.0 + 800.0)) / 10.0
    assert math.isclose(s_elev.t_flight, expected_t, rel_tol=1e-9)

    # Downward throw from h0 = 60 m, v0 = 10 m/s, g = 10 -> 60 - 10t - 5t^2 = 0 -> t = (-10 + sqrt(1300))/10
    p_down = SimulationParams(
        motion_type=MotionType.VERTICAL_THROW,
        h0=60.0,
        v0=10.0,
        g=10.0,
        direction=VerticalDirection.DOWNWARD,
    )
    s_down = model.summary(p_down)
    assert s_down.t_peak is None
    assert math.isclose(s_down.t_flight, (-10.0 + math.sqrt(1300.0)) / 10.0, rel_tol=1e-9)
    assert math.isclose(model.state_at(p_down, 0.0).vy, -10.0, rel_tol=1e-9)


def test_independence_of_motions_free_fall_vs_horizontal() -> None:
    ff = FreeFallModel()
    hz = HorizontalThrowModel()
    p_ff = SimulationParams(motion_type=MotionType.FREE_FALL, h0=45.0, g=10.0)
    p_hz = SimulationParams(motion_type=MotionType.HORIZONTAL_THROW, h0=45.0, v0=25.0, g=10.0)
    assert math.isclose(ff.summary(p_ff).t_flight, hz.summary(p_hz).t_flight, rel_tol=1e-9)
    assert math.isclose(hz.summary(p_hz).x_impact, 25.0 * 3.0, rel_tol=1e-9)


def test_oblique_complementary_angles_and_elevated_launch() -> None:
    model = ObliqueThrowModel()
    p30 = SimulationParams(motion_type=MotionType.OBLIQUE_THROW, v0=30.0, alpha_deg=30.0, g=10.0)
    p60 = SimulationParams(motion_type=MotionType.OBLIQUE_THROW, v0=30.0, alpha_deg=60.0, g=10.0)
    assert math.isclose(model.summary(p30).x_impact, model.summary(p60).x_impact, rel_tol=1e-9)

    p_cliff = SimulationParams(
        motion_type=MotionType.OBLIQUE_THROW, v0=20.0, alpha_deg=45.0, h0=25.0, g=10.0
    )
    s_cliff = model.summary(p_cliff)
    end_st = model.state_at(p_cliff, s_cliff.t_flight)
    assert math.isclose(end_st.h, 0.0, abs_tol=1e-6)
    assert s_cliff.x_impact > (20.0**2) / 10.0


@pytest.mark.parametrize("motion_type", list(MotionType))
def test_mechanical_energy_conservation(motion_type: MotionType) -> None:
    model = get_model(motion_type)
    params = model.default_params()
    s = model.summary(params)
    e0 = model.state_at(params, 0.0).em
    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
        st = model.state_at(params, s.t_flight * frac)
        assert math.isclose(st.em, e0, rel_tol=1e-6)


def test_step_by_step_milestone_snapping() -> None:
    model = ObliqueThrowModel()
    # v0=20, alpha=60, g=10 -> t_up = 2*sin(60) = 1.73205s (not a multiple of 0.1s!)
    p = SimulationParams(motion_type=MotionType.OBLIQUE_THROW, v0=20.0, alpha_deg=60.0, g=10.0)
    s = model.summary(p)
    assert s.t_peak is not None

    t = 1.70
    t_next = model.next_step_time(p, t, step_dt=0.10)
    # Must snap directly onto exact t_peak instead of jumping past it to 1.80!
    assert math.isclose(t_next, s.t_peak, abs_tol=1e-9)
    assert model.state_at(p, t_next).at_peak

    # Next single click must advance past t_peak immediately (no frozen duplicate frames)
    t_after = model.next_step_time(p, t_next, step_dt=0.10)
    assert t_after > s.t_peak + 0.05

    # Stepping backward from t_after must snap back to exact t_peak
    t_back = model.prev_step_time(p, t_after, step_dt=0.10)
    assert math.isclose(t_back, s.t_peak, abs_tol=1e-9)


def test_parameter_validation() -> None:
    with pytest.raises(ValueError):
        FreeFallModel().validate(SimulationParams(motion_type=MotionType.FREE_FALL, h0=0.0, g=10.0))
    with pytest.raises(ValueError):
        ObliqueThrowModel().validate(
            SimulationParams(motion_type=MotionType.OBLIQUE_THROW, v0=20.0, alpha_deg=90.0, g=10.0)
        )
    with pytest.raises(ValueError):
        VerticalThrowModel().validate(
            SimulationParams(
                motion_type=MotionType.VERTICAL_THROW,
                h0=0.0,
                v0=10.0,
                g=10.0,
                direction=VerticalDirection.DOWNWARD,
            )
        )
