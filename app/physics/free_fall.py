"""Case 1: Free Fall physics model (Oy upward, v0 = 0)."""

from __future__ import annotations

import math

from app.physics.base import (
    MotionModel,
    MotionSummary,
    MotionType,
    SimulationParams,
    StateAtTime,
)


class FreeFallModel(MotionModel):
    motion_type = MotionType.FREE_FALL

    def default_params(self) -> SimulationParams:
        return SimulationParams(
            motion_type=MotionType.FREE_FALL,
            h0=80.0,
            v0=0.0,
            g=10.0,
            mass=1.0,
        )

    def validate(self, params: SimulationParams) -> None:
        if params.h0 <= 0:
            raise ValueError("Initial height h0 must be positive (h0 > 0).")
        if params.g <= 0:
            raise ValueError("Gravitational acceleration g must be positive (g > 0).")
        if params.mass <= 0:
            raise ValueError("Mass must be positive (m > 0).")

    def summary(self, params: SimulationParams) -> MotionSummary:
        self.validate(params)
        t_f = math.sqrt(2.0 * params.h0 / params.g)
        v_max = math.sqrt(2.0 * params.g * params.h0)
        return MotionSummary(
            t_flight=t_f,
            t_peak=None,
            h_max=params.h0,
            x_peak=0.0,
            x_impact=0.0,
            v_impact=v_max,
            impact_angle_deg=-90.0,
            r_max_45=None,
            milestones=((t_f, "impact"),),
        )

    def state_at(self, params: SimulationParams, t: float) -> StateAtTime:
        info = self.summary(params)
        t_clamped = max(0.0, min(t, info.t_flight))
        h = max(0.0, params.h0 - 0.5 * params.g * t_clamped * t_clamped)
        vy = -params.g * t_clamped
        speed = abs(vy)
        at_impact = t_clamped >= info.t_flight - 1e-6
        if at_impact:
            h = 0.0
            vy = -info.v_impact
            speed = info.v_impact
        ek, ep, em = self.compute_energies(params.mass, params.g, h, speed)
        phase_key = "impact" if at_impact else "falling"
        return StateAtTime(
            t=t_clamped,
            x=0.0,
            h=h,
            vx=0.0,
            vy=vy,
            speed=speed,
            angle_deg=-90.0,
            ek=ek,
            ep=ep,
            em=em,
            at_peak=False,
            at_impact=at_impact,
            phase_key=phase_key,
        )
