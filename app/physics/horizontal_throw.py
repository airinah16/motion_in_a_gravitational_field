"""Case 3: Horizontal Throw physics model (Uniform Ox + Free Fall Oy)."""

from __future__ import annotations

import math

from app.physics.base import (
    MotionModel,
    MotionSummary,
    MotionType,
    SimulationParams,
    StateAtTime,
)


class HorizontalThrowModel(MotionModel):
    motion_type = MotionType.HORIZONTAL_THROW

    def default_params(self) -> SimulationParams:
        return SimulationParams(
            motion_type=MotionType.HORIZONTAL_THROW,
            h0=45.0,
            v0=20.0,
            g=10.0,
            mass=1.0,
        )

    def validate(self, params: SimulationParams) -> None:
        if params.h0 <= 0:
            raise ValueError("Launch height h0 must be positive (h0 > 0).")
        if params.v0 <= 0:
            raise ValueError("Initial horizontal velocity v0 must be positive (v0 > 0).")
        if params.g <= 0:
            raise ValueError("Gravitational acceleration g must be positive (g > 0).")
        if params.mass <= 0:
            raise ValueError("Mass must be positive (m > 0).")

    def summary(self, params: SimulationParams) -> MotionSummary:
        self.validate(params)
        t_f = math.sqrt(2.0 * params.h0 / params.g)
        d = params.v0 * t_f
        vy_impact = params.g * t_f
        v_max = math.hypot(params.v0, vy_impact)
        alpha_max = math.degrees(math.atan2(vy_impact, params.v0))
        return MotionSummary(
            t_flight=t_f,
            t_peak=None,
            h_max=params.h0,
            x_peak=0.0,
            x_impact=d,
            v_impact=v_max,
            impact_angle_deg=alpha_max,
            r_max_45=None,
            milestones=((t_f, "impact"),),
        )

    def state_at(self, params: SimulationParams, t: float) -> StateAtTime:
        info = self.summary(params)
        t_clamped = max(0.0, min(t, info.t_flight))
        x = params.v0 * t_clamped
        h = max(0.0, params.h0 - 0.5 * params.g * t_clamped * t_clamped)
        vx = params.v0
        vy = -params.g * t_clamped
        at_impact = t_clamped >= info.t_flight - 1e-6
        if at_impact:
            x = info.x_impact
            h = 0.0
            vy = -params.g * info.t_flight
        speed = math.hypot(vx, vy)
        angle_deg = math.degrees(math.atan2(abs(vy), vx))
        ek, ep, em = self.compute_energies(params.mass, params.g, h, speed)
        phase_key = "impact" if at_impact else "in_flight"
        return StateAtTime(
            t=t_clamped,
            x=x,
            h=h,
            vx=vx,
            vy=vy,
            speed=speed,
            angle_deg=angle_deg,
            ek=ek,
            ep=ep,
            em=em,
            at_peak=False,
            at_impact=at_impact,
            phase_key=phase_key,
        )
