"""Base data structures, gravity presets, and abstract motion model."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import StrEnum

import numpy as np


class MotionType(StrEnum):
    FREE_FALL = "free_fall"
    VERTICAL_THROW = "vertical_throw"
    HORIZONTAL_THROW = "horizontal_throw"
    OBLIQUE_THROW = "oblique_throw"


class VerticalDirection(StrEnum):
    UPWARD = "upward"
    DOWNWARD = "downward"


class StudyMode(StrEnum):
    THEORETICAL = "theoretical"
    CUSTOM_PARAMS = "custom_params"
    COMPARISON = "comparison"
    GRAPHS = "graphs"
    STROBOSCOPE = "stroboscope"
    TARGET_QUIZ = "target_quiz"


GRAVITY_PRESETS: dict[str, float] = {
    "textbook": 10.0,
    "earth": 9.81,
    "moon": 1.62,
    "mars": 3.72,
}


@dataclass(frozen=True)
class SimulationParams:
    motion_type: MotionType
    h0: float = 0.0
    v0: float = 0.0
    alpha_deg: float = 60.0
    g: float = 10.0
    direction: VerticalDirection = VerticalDirection.UPWARD
    mass: float = 1.0


@dataclass(frozen=True)
class StateAtTime:
    t: float
    x: float
    h: float
    vx: float
    vy: float
    speed: float
    angle_deg: float
    ek: float
    ep: float
    em: float
    at_peak: bool
    at_impact: bool
    phase_key: str


@dataclass(frozen=True)
class MotionSummary:
    t_flight: float
    t_peak: float | None
    h_max: float
    x_peak: float
    x_impact: float
    v_impact: float
    impact_angle_deg: float
    r_max_45: float | None
    milestones: tuple[tuple[float, str], ...]


class MotionModel(ABC):
    """Abstract interface for a gravitational motion physics engine."""

    motion_type: MotionType

    @abstractmethod
    def default_params(self) -> SimulationParams:
        """Return textbook theoretical default parameters."""

    @abstractmethod
    def validate(self, params: SimulationParams) -> None:
        """Raise ValueError if parameters are physically invalid."""

    @abstractmethod
    def summary(self, params: SimulationParams) -> MotionSummary:
        """Compute closed-form analytical milestones and extrema."""

    @abstractmethod
    def state_at(self, params: SimulationParams, t: float) -> StateAtTime:
        """Evaluate exact kinematic and energy state at physical time t."""

    def sample_trajectory(
        self, params: SimulationParams, num_points: int = 240
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Sample (t, x, h, vx, vy) evenly across [0, t_flight]."""
        self.validate(params)
        info = self.summary(params)
        t_arr = np.linspace(0.0, info.t_flight, num_points)
        states = [self.state_at(params, float(ti)) for ti in t_arr]
        x_arr = np.array([s.x for s in states], dtype=float)
        h_arr = np.array([s.h for s in states], dtype=float)
        vx_arr = np.array([s.vx for s in states], dtype=float)
        vy_arr = np.array([s.vy for s in states], dtype=float)
        return t_arr, x_arr, h_arr, vx_arr, vy_arr

    def recommended_step_dt(self, params: SimulationParams) -> float:
        """Return a clean, visible physical time step for manual stepping."""
        t_f = self.summary(params).t_flight
        if t_f <= 0.8:
            return 0.05
        if t_f <= 12.0:
            return 0.10
        if t_f <= 30.0:
            return 0.25
        return 0.50

    def next_step_time(
        self, params: SimulationParams, current_t: float, step_dt: float | None = None
    ) -> float:
        """Advance time by step_dt while snapping directly onto key milestones (PEAK / IMPACT)."""
        info = self.summary(params)
        dt = step_dt if step_dt is not None else self.recommended_step_dt(params)
        eps = 1e-6
        if current_t >= info.t_flight - eps:
            return info.t_flight

        target = min(current_t + dt, info.t_flight)
        for m_time, _ in info.milestones:
            if current_t + eps < m_time <= target + eps:
                return m_time
        return target

    def prev_step_time(
        self, params: SimulationParams, current_t: float, step_dt: float | None = None
    ) -> float:
        """Rewind time by step_dt while snapping cleanly onto milestones and t = 0."""
        info = self.summary(params)
        dt = step_dt if step_dt is not None else self.recommended_step_dt(params)
        eps = 1e-6
        if current_t <= eps:
            return 0.0

        target = max(current_t - dt, 0.0)
        for m_time, _ in reversed(info.milestones):
            if target - eps <= m_time < current_t - eps:
                return m_time
        return target

    @staticmethod
    def compute_energies(mass: float, g: float, h: float, speed: float) -> tuple[float, float, float]:
        ek = 0.5 * mass * speed * speed
        ep = mass * g * max(0.0, h)
        return ek, ep, ek + ep
