"""Case 2: Vertical Throw physics model (Upward & Downward, optional h0 >= 0)."""

from __future__ import annotations

import math

from app.physics.base import (
    MotionModel,
    MotionSummary,
    MotionType,
    SimulationParams,
    StateAtTime,
    VerticalDirection,
)


class VerticalThrowModel(MotionModel):
    motion_type = MotionType.VERTICAL_THROW

    def default_params(self) -> SimulationParams:
        return SimulationParams(
            motion_type=MotionType.VERTICAL_THROW,
            h0=0.0,
            v0=30.0,
            g=10.0,
            direction=VerticalDirection.UPWARD,
            mass=1.0,
        )

    def default_downward_params(self) -> SimulationParams:
        return SimulationParams(
            motion_type=MotionType.VERTICAL_THROW,
            h0=60.0,
            v0=15.0,
            g=10.0,
            direction=VerticalDirection.DOWNWARD,
            mass=1.0,
        )

    def validate(self, params: SimulationParams) -> None:
        if params.v0 <= 0:
            raise ValueError("Initial speed v0 must be positive (v0 > 0).")
        if params.g <= 0:
            raise ValueError("Gravitational acceleration g must be positive (g > 0).")
        if params.mass <= 0:
            raise ValueError("Mass must be positive (m > 0).")
        if params.direction == VerticalDirection.UPWARD and params.h0 < 0:
            raise ValueError("Initial height h0 must be >= 0 for upward vertical throw.")
        if params.direction == VerticalDirection.DOWNWARD and params.h0 <= 0:
            raise ValueError("Initial height h0 must be > 0 for downward vertical throw.")

    def summary(self, params: SimulationParams) -> MotionSummary:
        self.validate(params)
        v0 = params.v0
        h0 = params.h0
        g = params.g
        v_impact = math.sqrt(v0 * v0 + 2.0 * g * h0)

        if params.direction == VerticalDirection.UPWARD:
            t_up = v0 / g
            h_max = h0 + (v0 * v0) / (2.0 * g)
            t_flight = (v0 + v_impact) / g
            milestones = ((t_up, "peak"), (t_flight, "impact"))
            return MotionSummary(
                t_flight=t_flight,
                t_peak=t_up,
                h_max=h_max,
                x_peak=0.0,
                x_impact=0.0,
                v_impact=v_impact,
                impact_angle_deg=-90.0,
                r_max_45=None,
                milestones=milestones,
            )

        # Downward throw: v0y = -v0 from h0 > 0
        t_flight = (-v0 + v_impact) / g
        return MotionSummary(
            t_flight=t_flight,
            t_peak=None,
            h_max=h0,
            x_peak=0.0,
            x_impact=0.0,
            v_impact=v_impact,
            impact_angle_deg=-90.0,
            r_max_45=None,
            milestones=((t_flight, "impact"),),
        )

    def state_at(self, params: SimulationParams, t: float) -> StateAtTime:
        info = self.summary(params)
        t_clamped = max(0.0, min(t, info.t_flight))
        v0_signed = (
            params.v0 if params.direction == VerticalDirection.UPWARD else -params.v0
        )
        h = max(0.0, params.h0 + v0_signed * t_clamped - 0.5 * params.g * t_clamped * t_clamped)
        vy = v0_signed - params.g * t_clamped

        at_peak = info.t_peak is not None and abs(t_clamped - info.t_peak) <= 1e-4
        at_impact = t_clamped >= info.t_flight - 1e-6

        if at_peak:
            vy = 0.0
            h = info.h_max
        elif at_impact:
            h = 0.0
            vy = -info.v_impact

        speed = abs(vy)
        ek, ep, em = self.compute_energies(params.mass, params.g, h, speed)

        if at_impact:
            phase_key = "impact"
        elif at_peak or (params.direction == VerticalDirection.UPWARD and abs(vy) < 0.05):
            phase_key = "peak"
        elif vy > 0:
            phase_key = "rising"
        else:
            phase_key = "falling"

        return StateAtTime(
            t=t_clamped,
            x=0.0,
            h=h,
            vx=0.0,
            vy=vy,
            speed=speed,
            angle_deg=90.0 if vy >= 0 else -90.0,
            ek=ek,
            ep=ep,
            em=em,
            at_peak=at_peak,
            at_impact=at_impact,
            phase_key=phase_key,
        )
