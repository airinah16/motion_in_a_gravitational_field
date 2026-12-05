"""Case 4: Oblique Throw physics model (supports both h0 = 0 and h0 > 0)."""

from __future__ import annotations

import math

import numpy as np

from app.physics.base import (
    MotionModel,
    MotionSummary,
    MotionType,
    SimulationParams,
    StateAtTime,
)


class ObliqueThrowModel(MotionModel):
    motion_type = MotionType.OBLIQUE_THROW

    def default_params(self) -> SimulationParams:
        return SimulationParams(
            motion_type=MotionType.OBLIQUE_THROW,
            h0=0.0,
            v0=30.0,
            alpha_deg=60.0,
            g=10.0,
            mass=1.0,
        )

    def validate(self, params: SimulationParams) -> None:
        if params.v0 <= 0:
            raise ValueError("Initial velocity v0 must be positive (v0 > 0).")
        if not (0.0 < params.alpha_deg < 90.0):
            raise ValueError("Launch angle α must be strictly between 0° and 90°.")
        if params.h0 < 0:
            raise ValueError("Initial height h0 must be >= 0.")
        if params.g <= 0:
            raise ValueError("Gravitational acceleration g must be positive (g > 0).")
        if params.mass <= 0:
            raise ValueError("Mass must be positive (m > 0).")

    def reference_45_trajectory(
        self, params: SimulationParams, num_points: int = 120
    ) -> tuple[np.ndarray, np.ndarray, float, float]:
        """Compute reference 45° trajectory for the same v0, h0, g."""
        self.validate(params)
        v45 = params.v0 * math.sqrt(0.5)
        t_45 = (v45 + math.sqrt(v45 * v45 + 2.0 * params.g * params.h0)) / params.g
        r_45 = v45 * t_45
        h_max_45 = params.h0 + (v45 * v45) / (2.0 * params.g)
        t_arr = np.linspace(0.0, t_45, num_points)
        x_arr = v45 * t_arr
        h_arr = np.maximum(0.0, params.h0 + v45 * t_arr - 0.5 * params.g * t_arr * t_arr)
        return x_arr, h_arr, r_45, h_max_45

    def summary(self, params: SimulationParams) -> MotionSummary:
        self.validate(params)
        alpha = math.radians(params.alpha_deg)
        v0x = params.v0 * math.cos(alpha)
        v0y = params.v0 * math.sin(alpha)
        g = params.g

        t_up = v0y / g
        h_max = params.h0 + (v0y * v0y) / (2.0 * g)
        x_peak = v0x * t_up
        vy_impact_mag = math.sqrt(v0y * v0y + 2.0 * g * params.h0)
        t_flight = (v0y + vy_impact_mag) / g
        r_range = v0x * t_flight
        v_impact = math.hypot(v0x, vy_impact_mag)
        impact_angle_deg = -math.degrees(math.atan2(vy_impact_mag, v0x))

        v45 = params.v0 * math.sqrt(0.5)
        t_45 = (v45 + math.sqrt(v45 * v45 + 2.0 * g * params.h0)) / g
        r_45 = v45 * t_45

        return MotionSummary(
            t_flight=t_flight,
            t_peak=t_up,
            h_max=h_max,
            x_peak=x_peak,
            x_impact=r_range,
            v_impact=v_impact,
            impact_angle_deg=impact_angle_deg,
            r_max_45=r_45,
            milestones=((t_up, "peak"), (t_flight, "impact")),
        )

    def state_at(self, params: SimulationParams, t: float) -> StateAtTime:
        info = self.summary(params)
        t_clamped = max(0.0, min(t, info.t_flight))
        alpha = math.radians(params.alpha_deg)
        v0x = params.v0 * math.cos(alpha)
        v0y = params.v0 * math.sin(alpha)

        x = v0x * t_clamped
        h = max(0.0, params.h0 + v0y * t_clamped - 0.5 * params.g * t_clamped * t_clamped)
        vx = v0x
        vy = v0y - params.g * t_clamped

        at_peak = info.t_peak is not None and abs(t_clamped - info.t_peak) <= 1e-4
        at_impact = t_clamped >= info.t_flight - 1e-6

        if at_peak:
            vy = 0.0
            x = info.x_peak
            h = info.h_max
        elif at_impact:
            x = info.x_impact
            h = 0.0
            vy = -math.sqrt(v0y * v0y + 2.0 * params.g * params.h0)

        speed = math.hypot(vx, vy)
        angle_deg = math.degrees(math.atan2(vy, vx))
        ek, ep, em = self.compute_energies(params.mass, params.g, h, speed)

        if at_impact:
            phase_key = "impact"
        elif at_peak or abs(vy) < 0.05:
            phase_key = "peak"
        elif vy > 0:
            phase_key = "rising"
        else:
            phase_key = "falling"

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
            at_peak=at_peak,
            at_impact=at_impact,
            phase_key=phase_key,
        )
