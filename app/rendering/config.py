"""Configuration dataclass for UI-agnostic Matplotlib scene rendering."""

from __future__ import annotations

from dataclasses import dataclass

from app.physics import SimulationParams


@dataclass(frozen=True)
class RenderConfig:
    params: SimulationParams
    comparison_params: SimulationParams | None = None
    preview_only: bool = False
    plot_only: bool = False
    show_graphs: bool = False
    show_kinematics: bool = True
    show_energy: bool = True
    strobe_enabled: bool = False
    strobe_dt: float = 0.5
    strobe_projections: bool = True
    target_metric: str | None = None  # "range" | "h_max" | "t_flight" | "v_impact"
    target_guess: float | None = None
    target_revealed: bool = False
