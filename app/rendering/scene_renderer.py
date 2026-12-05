"""UI-agnostic Matplotlib scene renderer for live canvas, GIF, and PNG exports."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
from matplotlib.figure import Figure
from matplotlib.gridspec import GridSpec

from app.i18n import Translator
from app.physics import (
    MotionSummary,
    MotionType,
    ObliqueThrowModel,
    SimulationParams,
    StateAtTime,
    VerticalDirection,
    get_model,
)
from app.rendering.config import RenderConfig
from app.rendering.formulas import get_formulas_text

COLOR_NAVY = "#1B365D"
COLOR_BLUE = "#2563EB"
COLOR_GREEN = "#15803D"
COLOR_RED = "#C53030"
COLOR_TEAL = "#0F5156"
COLOR_AMBER = "#D97706"
COLOR_ORANGE = "#EA580C"
COLOR_SLATE = "#64748B"


class SceneRenderer:
    """Renders any gravitational motion case onto an arbitrary Matplotlib Figure."""

    def __init__(self) -> None:
        self.fig: Figure | None = None
        self.config: RenderConfig | None = None
        self.tr: Translator = Translator("ro")

        self.ax: Any = None
        self.ax_info: Any = None
        self.ax_h: Any = None
        self.ax_v: Any = None
        self.ax_e: Any = None

        self.summary_a: MotionSummary | None = None
        self.summary_b: MotionSummary | None = None
        self.t_arr_a: np.ndarray = np.array([])
        self.x_arr_a: np.ndarray = np.array([])
        self.h_arr_a: np.ndarray = np.array([])
        self.vy_arr_a: np.ndarray = np.array([])
        self.t_arr_b: np.ndarray = np.array([])
        self.x_arr_b: np.ndarray = np.array([])
        self.h_arr_b: np.ndarray = np.array([])

        self.v_scale: float = 1.5
        self.x_anchor_a: float = 6.0
        self.x_anchor_b: float = 13.0
        self.is_1d: bool = False

        # Artists
        self.artists: dict[str, Any] = {}

    def total_duration(self) -> float:
        if self.summary_a is None:
            return 1.0
        if self.summary_b is not None:
            return max(self.summary_a.t_flight, self.summary_b.t_flight)
        return self.summary_a.t_flight

    def configure(self, fig: Figure, config: RenderConfig, tr: Translator) -> None:
        """Build the figure layout and static artists for the given RenderConfig."""
        self.fig = fig
        self.config = config
        self.tr = tr
        self.artists.clear()
        fig.clear()
        fig.patch.set_facecolor("#FFFFFF")

        params_a = config.params
        model_a = get_model(params_a.motion_type)
        model_a.validate(params_a)
        self.summary_a = model_a.summary(params_a)
        self.t_arr_a, self.x_arr_a, self.h_arr_a, _, self.vy_arr_a = model_a.sample_trajectory(
            params_a, 240
        )

        params_b = config.comparison_params
        if params_b is not None:
            model_b = get_model(params_b.motion_type)
            model_b.validate(params_b)
            self.summary_b = model_b.summary(params_b)
            self.t_arr_b, self.x_arr_b, self.h_arr_b, _, _ = model_b.sample_trajectory(
                params_b, 240
            )
        else:
            self.summary_b = None
            self.t_arr_b = np.array([])
            self.x_arr_b = np.array([])
            self.h_arr_b = np.array([])

        # Determine if purely 1D (both primary and optional comparison are 1D)
        is_a_1d = params_a.motion_type in (MotionType.FREE_FALL, MotionType.VERTICAL_THROW)
        is_b_1d = params_b is None or params_b.motion_type in (
            MotionType.FREE_FALL,
            MotionType.VERTICAL_THROW,
        )
        self.is_1d = is_a_1d and is_b_1d

        # Build figure title
        fig.suptitle(self._build_title(params_a, params_b), fontsize=13.5, fontweight="bold")

        # Create layout
        self.ax_info = None
        self.ax_h = None
        self.ax_v = None
        self.ax_e = None

        if config.plot_only:
            self.ax = fig.add_subplot(111)
            fig.subplots_adjust(left=0.09, right=0.96, top=0.90, bottom=0.11)
        elif config.show_graphs and (config.show_kinematics or config.show_energy):
            gs = GridSpec(
                1, 2, figure=fig, width_ratios=[1.55, 1.15],
                left=0.07, right=0.97, top=0.89, bottom=0.10, wspace=0.18,
            )
            self.ax = fig.add_subplot(gs[0, 0])
            n_rows = (2 if config.show_kinematics else 0) + (1 if config.show_energy else 0)
            right_gs = gs[0, 1].subgridspec(n_rows, 1, hspace=0.45)
            row = 0
            if config.show_kinematics:
                self.ax_h = fig.add_subplot(right_gs[row, 0])
                row += 1
                self.ax_v = fig.add_subplot(right_gs[row, 0])
                row += 1
            if config.show_energy:
                self.ax_e = fig.add_subplot(right_gs[row, 0])
        else:
            width_ratios = [1.55, 1.15] if self.is_1d else [1.80, 1.12]
            gs = GridSpec(
                1, 2, figure=fig, width_ratios=width_ratios,
                left=0.07, right=0.97, top=0.89, bottom=0.10, wspace=0.10,
            )
            self.ax = fig.add_subplot(gs[0, 0])
            self.ax_info = fig.add_subplot(gs[0, 1])

        self._setup_main_axes()
        if self.ax_info is not None:
            self._setup_info_panel()
        if self.ax_h is not None or self.ax_v is not None or self.ax_e is not None:
            self._setup_graph_panels()

        self.draw_at_time(0.0, paused=config.preview_only)

    def _build_title(
        self, params_a: SimulationParams, params_b: SimulationParams | None
    ) -> str:
        tr = self.tr
        if params_b is not None:
            base = self._short_case_label(params_a)
            comp = self._short_case_label(params_b)
            return f"{base}  vs  {comp}"

        mt = params_a.motion_type
        if mt == MotionType.FREE_FALL:
            return tr.t("motion_free_fall_plot_title")
        if mt == MotionType.VERTICAL_THROW:
            if params_a.direction == VerticalDirection.DOWNWARD:
                return tr.t("motion_vertical_down_plot_title")
            return tr.t("motion_vertical_up_plot_title")
        if mt == MotionType.HORIZONTAL_THROW:
            return tr.t("motion_horizontal_throw_plot_title")
        return (
            rf"{tr.t('motion_oblique_throw_plot_title')} "
            rf"($v_0 = {params_a.v0:.0f}$ m/s, $\alpha = {params_a.alpha_deg:.0f}^\circ$, "
            rf"$h_0 = {params_a.h0:.0f}$ m)"
        )

    def _short_case_label(self, p: SimulationParams) -> str:
        tr = self.tr
        if p.motion_type == MotionType.FREE_FALL:
            return f"{tr.t('motion_free_fall_title')} (h0={p.h0:.0f}m, g={p.g:.2g})"
        if p.motion_type == MotionType.VERTICAL_THROW:
            arrow = "↑" if p.direction == VerticalDirection.UPWARD else "↓"
            return f"{tr.t('motion_vertical_throw_title')} {arrow} (v0={p.v0:.0f}, g={p.g:.2g})"
        if p.motion_type == MotionType.HORIZONTAL_THROW:
            return f"{tr.t('motion_horizontal_throw_title')} (v0={p.v0:.0f}, h0={p.h0:.0f}, g={p.g:.2g})"
        return f"{tr.t('motion_oblique_throw_title')} (v0={p.v0:.0f}, α={p.alpha_deg:.0f}°, g={p.g:.2g})"

    def _setup_main_axes(self) -> None:
        assert self.config is not None and self.summary_a is not None
        ax = self.ax
        p_a = self.config.params
        p_b = self.config.comparison_params
        s_a = self.summary_a
        s_b = self.summary_b
        tr = self.tr
        preview = self.config.preview_only
        masked = self.config.target_metric is not None and not self.config.target_revealed

        max_h = max(s_a.h_max, p_a.h0, 10.0)
        max_x = max(s_a.x_impact, 10.0)
        max_v = max(s_a.v_impact, p_a.v0, 5.0)

        if s_b is not None and p_b is not None:
            max_h = max(max_h, s_b.h_max, p_b.h0)
            max_x = max(max_x, s_b.x_impact)
            max_v = max(max_v, s_b.v_impact, p_b.v0)

        # Include 45° reference curve bounds for single oblique throw
        ref_45_data = None
        if (
            p_a.motion_type == MotionType.OBLIQUE_THROW
            and p_b is None
            and not preview
            and not masked
        ):
            model = ObliqueThrowModel()
            x_ref, h_ref, r_45, h_max_45 = model.reference_45_trajectory(p_a)
            ref_45_data = (x_ref, h_ref, r_45, h_max_45)
            max_h = max(max_h, h_max_45)
            max_x = max(max_x, r_45)

        # Include user target guess in axis bounds if in Target mode
        if self.config.target_metric == "range" and self.config.target_guess is not None:
            max_x = max(max_x, self.config.target_guess * 1.1)
        elif self.config.target_metric == "h_max" and self.config.target_guess is not None:
            max_h = max(max_h, self.config.target_guess * 1.1)

        # Dynamic velocity vector scaling so arrows remain proportionate for any parameters
        span_ref = max_h if self.is_1d else max(max_h, max_x * 0.65)
        target_arrow_len = max(span_ref * 0.30, 4.0)
        self.v_scale = max(max_v / target_arrow_len, 0.25)

        y_bottom = -max(span_ref * 0.34, 8.0)
        y_top = max_h + max(span_ref * 0.26, 6.0)

        if self.is_1d:
            self.x_anchor_a = 6.0 if p_b is None else 4.0
            self.x_anchor_b = 14.0
            ax.set_xlim(-16.0, 26.0)
            ax.set_ylim(y_bottom, y_top)
        else:
            self.x_anchor_a = 0.0
            self.x_anchor_b = 0.0
            x_left = -max(max_x * 0.16, 6.0)
            x_right = max_x + max(max_x * 0.25, 10.0)
            ax.set_xlim(x_left, x_right)
            ax.set_ylim(y_bottom, y_top)
            # Keep aspect balanced without distorting extreme trajectories
            if 0.25 <= (max_h / max(max_x, 1.0)) <= 2.5:
                ax.set_aspect("equal", adjustable="box")

        ax.axhline(0, color="black", linewidth=2.0, zorder=2)
        ax.axvline(0, color="gray", linewidth=1.0, linestyle="--", alpha=0.7)
        ax.set_xlabel("x [m]", fontsize=10)
        ax.set_ylabel("h [m]", fontsize=10)
        ax.grid(True, alpha=0.3)

        # Gravity arrow g
        x_lim = ax.get_xlim()
        y_lim = ax.get_ylim()
        g_x = x_lim[1] - (x_lim[1] - x_lim[0]) * 0.13
        g_y = y_lim[1] - (y_lim[1] - y_lim[0]) * 0.12
        g_len = (y_lim[1] - y_lim[0]) * 0.16
        ax.quiver(
            [g_x], [g_y], [0], [-g_len],
            angles="xy", scale_units="xy", scale=1,
            color=COLOR_RED, width=0.009 if not self.is_1d else 0.012,
        )
        ax.text(
            g_x + (x_lim[1] - x_lim[0]) * 0.025,
            g_y - g_len * 0.55,
            rf"$\vec{{g}}$ ({p_a.g:g})",
            color=COLOR_RED,
            fontsize=11.5,
            fontweight="bold",
        )

        # Initial height h0 marker (always visible when h0 > 0)
        if p_a.h0 > 1e-6:
            ax.axhline(p_a.h0, color=COLOR_NAVY, linestyle="--", linewidth=1.0, alpha=0.45)
            dim_x = -7.0 if self.is_1d else x_lim[0] * 0.45
            ax.annotate(
                "", xy=(dim_x, p_a.h0), xytext=(dim_x, 0),
                arrowprops={"arrowstyle": "<->", "color": COLOR_NAVY, "lw": 1.4},
            )
            ax.text(
                dim_x - (x_lim[1] - x_lim[0]) * 0.02,
                p_a.h0 / 2.0,
                rf"$h_0={p_a.h0:.1f}$ m",
                color=COLOR_NAVY, fontsize=9.5, fontweight="bold", ha="right", va="center",
            )

        # Reference 45° curve (oblique throw only, hidden in preview/quiz)
        if ref_45_data is not None:
            x_ref, h_ref, r_45, _ = ref_45_data
            ax.plot(
                x_ref, h_ref, color="#F59E0B", linestyle=":", linewidth=1.5,
                label=rf"{tr.t('ref_45_label')} ($R_{{45}}={r_45:.1f}$ m)",
                zorder=1,
            )
            ax.plot(r_45, 0, "D", color=COLOR_AMBER, markersize=5.5, zorder=4)

        # Dashed trajectory guides & dimension arrows (hidden in preview_only or masked quiz mode)
        if not preview and not masked:
            if self.is_1d:
                ax.plot(
                    [self.x_anchor_a, self.x_anchor_a], [0, s_a.h_max],
                    color="lightgray", linestyle=":", linewidth=1.6,
                )
                if s_a.t_peak is not None:
                    ax.axhline(s_a.h_max, color=COLOR_RED, linestyle="--", linewidth=1.1, alpha=0.65)
                    dim_h_x = -11.5 if p_a.h0 > 1e-6 else -7.0
                    ax.annotate(
                        "", xy=(dim_h_x, s_a.h_max), xytext=(dim_h_x, 0),
                        arrowprops={"arrowstyle": "<->", "color": COLOR_RED, "lw": 1.4},
                    )
                    ax.text(
                        dim_h_x - 0.8, s_a.h_max * 0.52,
                        rf"$h_{{\max}}={s_a.h_max:.1f}$ m",
                        color=COLOR_RED, fontsize=9.2, fontweight="bold", ha="right", va="center",
                    )
            else:
                ax.plot(
                    self.x_arr_a, self.h_arr_a, color="#94A3B8", linestyle="--",
                    linewidth=1.1, zorder=1,
                )
                # Range dimension arrow
                y_dim = y_bottom * 0.36
                ax.annotate(
                    "", xy=(s_a.x_impact, y_dim), xytext=(0, y_dim),
                    arrowprops={"arrowstyle": "<->", "color": COLOR_TEAL, "lw": 1.5},
                )
                r_sym = "d" if p_a.motion_type == MotionType.HORIZONTAL_THROW else "R"
                ax.text(
                    s_a.x_impact / 2.0, y_dim - abs(y_bottom) * 0.14,
                    rf"${r_sym} = {s_a.x_impact:.1f}\,\mathrm{{m}}$ ({tr.t('range_word')})",
                    color=COLOR_TEAL, fontsize=9.8, fontweight="bold", ha="center", va="top",
                )
                if s_a.t_peak is not None:
                    ax.annotate(
                        "", xy=(s_a.x_peak, s_a.h_max), xytext=(s_a.x_peak, 0),
                        arrowprops={"arrowstyle": "<->", "color": COLOR_RED, "lw": 1.3, "ls": "--"},
                    )
                    ax.text(
                        s_a.x_peak + (x_lim[1] - x_lim[0]) * 0.015,
                        s_a.h_max * 0.45,
                        rf"$h_{{\max}}={s_a.h_max:.1f}$ m",
                        color=COLOR_RED, fontsize=9.0, fontweight="bold", ha="left", va="center",
                    )

            if p_b is not None and s_b is not None:
                if self.is_1d:
                    ax.plot(
                        [self.x_anchor_b, self.x_anchor_b], [0, s_b.h_max],
                        color="#FED7AA", linestyle=":", linewidth=1.6,
                    )
                else:
                    xb_guide = (
                        np.full_like(self.h_arr_b, self.x_anchor_b)
                        if p_b.motion_type in (MotionType.FREE_FALL, MotionType.VERTICAL_THROW)
                        else self.x_arr_b
                    )
                    ax.plot(
                        xb_guide, self.h_arr_b, color="#FDBA74", linestyle="--",
                        linewidth=1.1, zorder=1,
                    )

        # Target quiz visual flag
        if self.config.target_metric is not None and self.config.target_guess is not None:
            guess = self.config.target_guess
            if self.config.target_metric == "range" and not self.is_1d:
                ax.plot([guess], [0], marker="v", color="#9333EA", markersize=12, zorder=7)
                ax.axvline(guess, color="#9333EA", linestyle=":", linewidth=1.3, alpha=0.8)
                ax.text(
                    guess, max_h * 0.08 + 1.5,
                    f"{tr.t('target_badge')}: {guess:.1f} m",
                    color="#7E22CE", fontsize=9, fontweight="bold", ha="center",
                    bbox={"boxstyle": "round,pad=0.25", "facecolor": "#FAF5FF", "edgecolor": "#9333EA"},
                )
            elif self.config.target_metric == "h_max":
                ax.axhline(guess, color="#9333EA", linestyle=":", linewidth=1.4, alpha=0.85)
                ax.text(
                    x_lim[0] + (x_lim[1] - x_lim[0]) * 0.12,
                    guess + (y_lim[1] - y_lim[0]) * 0.02,
                    f"{tr.t('target_badge')}: h={guess:.1f} m",
                    color="#7E22CE", fontsize=9, fontweight="bold",
                    bbox={"boxstyle": "round,pad=0.2", "facecolor": "#FAF5FF", "edgecolor": "#9333EA"},
                )

        # Animated Primary Artists (Body A)
        (traj_a,) = ax.plot(
            [], [], color=COLOR_NAVY, linewidth=2.4, zorder=3,
            label=tr.t("comp_body_a") if p_b is not None else None,
        )
        (ball_a,) = ax.plot([], [], "o", color=COLOR_NAVY, markersize=11, zorder=6)
        (proj_h,) = ax.plot([], [], ":", color="gray", linewidth=1.0, zorder=3)
        (proj_v,) = ax.plot([], [], ":", color="gray", linewidth=1.0, zorder=3)

        # Stroboscopic artists
        (strobe_dots,) = ax.plot(
            [], [], "o", color="#4F46E5", markersize=6.5, alpha=0.65, zorder=4
        )
        (strobe_proj_x,) = ax.plot([], [], ":", color="#818CF8", linewidth=0.9, alpha=0.65, zorder=2)
        (strobe_proj_y,) = ax.plot([], [], ":", color="#818CF8", linewidth=0.9, alpha=0.65, zorder=2)

        # Velocity vectors for Primary Body A
        x0_a = self.x_anchor_a if self.is_1d else 0.0
        if self.is_1d:
            vec_v = ax.quiver(
                [x0_a], [p_a.h0], [0], [0],
                angles="xy", scale_units="xy", scale=self.v_scale,
                color=COLOR_BLUE, width=0.013, zorder=5,
            )
            v_label = ax.text(x0_a + 1.8, p_a.h0, r"$\vec{v}(t)$", color=COLOR_BLUE, fontsize=11)
            (h_line,) = ax.plot([], [], color=COLOR_GREEN, linewidth=2.1, alpha=0.75)
            h_label = ax.text(x0_a - 3.0, p_a.h0 / 2.0, "", color=COLOR_GREEN, fontsize=9.5, ha="center")
            vec_vx = None
            vec_vy = None
        else:
            vec_vx = ax.quiver(
                [0], [p_a.h0], [0], [0],
                angles="xy", scale_units="xy", scale=self.v_scale,
                color=COLOR_BLUE, width=0.0085, zorder=4,
                label=rf"$\vec{{v}}_x$ ({tr.t('constant_word')})",
            )
            vec_vy = ax.quiver(
                [0], [p_a.h0], [0], [0],
                angles="xy", scale_units="xy", scale=self.v_scale,
                color=COLOR_GREEN, width=0.0085, zorder=4,
                label=r"$\vec{v}_y(t)$",
            )
            vec_v = ax.quiver(
                [0], [p_a.h0], [0], [0],
                angles="xy", scale_units="xy", scale=self.v_scale,
                color=COLOR_RED, width=0.0105, zorder=5,
                label=rf"$\vec{{v}}(t)$ ({tr.t('resultant_word')})",
            )
            v_label = None
            h_line = None
            h_label = None

        # Peak and Impact Highlights
        (peak_dot,) = ax.plot([], [], "o", color=COLOR_RED, markersize=14, alpha=0.38, zorder=4)
        peak_text = ax.text(
            0, 0, "", color=COLOR_RED, fontsize=9.0, fontweight="bold", ha="center",
            bbox={"boxstyle": "round,pad=0.28", "facecolor": "#FEF2F2", "edgecolor": COLOR_RED},
            visible=False, zorder=8,
        )
        (impact_dot,) = ax.plot([], [], "o", color=COLOR_TEAL, markersize=14, alpha=0.40, zorder=4)
        impact_text = ax.text(
            0, 0, "", color=COLOR_RED, fontsize=9.0, fontweight="bold", ha="center",
            bbox={"boxstyle": "round,pad=0.28", "facecolor": "#FEF2F2", "edgecolor": COLOR_RED},
            visible=False, zorder=8,
        )

        # Comparison Body B Artists
        traj_b = None
        ball_b = None
        if p_b is not None:
            (traj_b,) = ax.plot(
                [], [], color=COLOR_ORANGE, linewidth=2.2, linestyle="-.", zorder=3,
                label=tr.t("comp_body_b"),
            )
            (ball_b,) = ax.plot([], [], "s", color=COLOR_ORANGE, markersize=9.5, zorder=6)

        if not self.is_1d or p_b is not None:
            ax.legend(loc="upper left" if p_a.motion_type == MotionType.OBLIQUE_THROW else "lower left", fontsize=8.4)

        self.artists.update(
            {
                "traj_a": traj_a,
                "ball_a": ball_a,
                "proj_h": proj_h,
                "proj_v": proj_v,
                "strobe_dots": strobe_dots,
                "strobe_proj_x": strobe_proj_x,
                "strobe_proj_y": strobe_proj_y,
                "vec_vx": vec_vx,
                "vec_vy": vec_vy,
                "vec_v": vec_v,
                "v_label": v_label,
                "h_line": h_line,
                "h_label": h_label,
                "peak_dot": peak_dot,
                "peak_text": peak_text,
                "impact_dot": impact_dot,
                "impact_text": impact_text,
                "traj_b": traj_b,
                "ball_b": ball_b,
            }
        )

    def _setup_info_panel(self) -> None:
        assert self.config is not None
        ax_info = self.ax_info
        ax_info.axis("off")

        formulas = get_formulas_text(self.config.params, self.tr)
        ax_info.text(
            0.02, 0.97, formulas, fontsize=10.5, va="top",
            bbox={"boxstyle": "round,pad=0.55", "facecolor": "#F1F5FB", "edgecolor": "#CBD5E1"},
        )
        live_text = ax_info.text(
            0.02, 0.34, "", fontsize=9.8, va="top", family="monospace",
            bbox={"boxstyle": "round,pad=0.45", "facecolor": "#FEFCE8", "edgecolor": "#CA8A04"},
        )
        self.artists["live_text"] = live_text

    def _setup_graph_panels(self) -> None:
        assert self.config is not None and self.summary_a is not None
        p_a = self.config.params
        s_a = self.summary_a
        tr = self.tr
        t_end = max(s_a.t_flight, 0.1)

        if self.ax_h is not None:
            ax_h = self.ax_h
            ax_h.set_title(tr.t("kinematics_h_title"), fontsize=9.5, fontweight="bold")
            ax_h.set_xlim(0, t_end * 1.05)
            ax_h.set_ylim(-max(s_a.h_max * 0.08, 1.0), max(s_a.h_max * 1.15, 5.0))
            ax_h.set_xlabel("t [s]", fontsize=8.5)
            ax_h.set_ylabel("h [m]", fontsize=8.5)
            ax_h.grid(True, alpha=0.3)
            if not self.config.preview_only:
                ax_h.plot(self.t_arr_a, self.h_arr_a, color="#CBD5E1", linestyle="--", linewidth=1.0)
            (h_curve,) = ax_h.plot([], [], color=COLOR_NAVY, linewidth=2.0)
            (h_pt,) = ax_h.plot([], [], "o", color=COLOR_RED, markersize=6)
            self.artists["graph_h_curve"] = h_curve
            self.artists["graph_h_pt"] = h_pt

        if self.ax_v is not None:
            ax_v = self.ax_v
            ax_v.set_title(tr.t("kinematics_v_title"), fontsize=9.5, fontweight="bold")
            ax_v.set_xlim(0, t_end * 1.05)
            vy_min = float(np.min(self.vy_arr_a)) if len(self.vy_arr_a) else -10.0
            vy_max = float(np.max(self.vy_arr_a)) if len(self.vy_arr_a) else 10.0
            pad = max((vy_max - vy_min) * 0.15, 2.0)
            ax_v.set_ylim(vy_min - pad, vy_max + pad)
            ax_v.axhline(0, color="black", linewidth=0.9, alpha=0.6)
            ax_v.set_xlabel("t [s]", fontsize=8.5)
            ax_v.set_ylabel("v_y [m/s]", fontsize=8.5)
            ax_v.grid(True, alpha=0.3)
            if not self.config.preview_only:
                ax_v.plot(self.t_arr_a, self.vy_arr_a, color="#CBD5E1", linestyle="--", linewidth=1.0)
            (v_curve,) = ax_v.plot([], [], color=COLOR_GREEN, linewidth=2.0)
            (v_pt,) = ax_v.plot([], [], "o", color=COLOR_RED, markersize=6)
            self.artists["graph_v_curve"] = v_curve
            self.artists["graph_v_pt"] = v_pt

        if self.ax_e is not None:
            ax_e = self.ax_e
            ax_e.set_title(tr.t("energy_title"), fontsize=9.5, fontweight="bold")
            init_state = get_model(p_a.motion_type).state_at(p_a, 0.0)
            e_max = max(init_state.em * 1.18, 10.0)
            bars = ax_e.bar(
                ["Ek", "Ep", "Em"],
                [init_state.ek, init_state.ep, init_state.em],
                color=[COLOR_BLUE, COLOR_GREEN, COLOR_AMBER],
                width=0.55,
            )
            ax_e.set_ylim(0, e_max)
            ax_e.set_ylabel("E [J]", fontsize=8.5)
            ax_e.grid(True, axis="y", alpha=0.3)
            e_labels = [
                ax_e.text(i, 0, "", ha="center", va="bottom", fontsize=8.2, fontweight="bold")
                for i in range(3)
            ]
            self.artists["energy_bars"] = bars
            self.artists["energy_labels"] = e_labels

    def draw_at_time(self, t: float, paused: bool = False) -> StateAtTime:
        """Update all dynamic artists for physical time t."""
        assert self.config is not None and self.summary_a is not None
        p_a = self.config.params
        s_a = self.summary_a
        model_a = get_model(p_a.motion_type)
        st = model_a.state_at(p_a, t)
        tr = self.tr
        preview = self.config.preview_only
        masked = self.config.target_metric is not None and not self.config.target_revealed

        x_pos = self.x_anchor_a if self.is_1d else st.x
        y_pos = st.h

        # Ball & Trajectory A
        self.artists["ball_a"].set_data([x_pos], [y_pos])
        if preview or self.is_1d:
            self.artists["traj_a"].set_data([], [])
        else:
            mask = self.t_arr_a <= st.t + 1e-6
            xs = np.append(self.x_arr_a[mask], st.x)
            hs = np.append(self.h_arr_a[mask], st.h)
            self.artists["traj_a"].set_data(xs, hs)

        # Velocity vectors
        if self.is_1d:
            vec_v = self.artists["vec_v"]
            v_label = self.artists["v_label"]
            vec_v.set_offsets([[x_pos, y_pos]])
            vec_v.set_UVC([0], [st.vy])

            if st.at_peak or (
                p_a.motion_type == MotionType.VERTICAL_THROW
                and p_a.direction == VerticalDirection.UPWARD
                and abs(st.vy) < 0.15
                and not preview
            ):
                vec_v.set_color(COLOR_RED)
                v_label.set_text("v = 0")
                v_label.set_color(COLOR_RED)
                v_label.set_position((x_pos + 1.8, y_pos))
            elif st.vy > 0:
                vec_v.set_color(COLOR_BLUE)
                v_label.set_text(r"$\vec{v}(t)$")
                v_label.set_color(COLOR_BLUE)
                v_label.set_position((x_pos + 1.8, y_pos + st.vy / (2.0 * self.v_scale)))
            else:
                color = COLOR_BLUE if p_a.motion_type == MotionType.FREE_FALL else COLOR_GREEN
                vec_v.set_color(color)
                v_label.set_text(r"$\vec{v}(t)$" if abs(st.vy) > 1e-3 else r"$v_0 = 0$")
                v_label.set_color(color)
                v_label.set_position((x_pos + 1.8, y_pos + st.vy / (2.0 * self.v_scale)))

            # Dynamic h(t) line for free fall / 1D
            h_line = self.artists["h_line"]
            h_label = self.artists["h_label"]
            if p_a.motion_type == MotionType.FREE_FALL and not preview:
                hx = x_pos - 3.2
                h_line.set_data([hx, hx], [0, st.h])
                if st.h > max(s_a.h_max * 0.08, 2.0):
                    h_label.set_position((hx - 0.5, st.h / 2.0))
                    h_label.set_text(f"h={st.h:.1f}m")
                else:
                    h_label.set_text("")
            else:
                h_line.set_data([], [])
                h_label.set_text("")
        else:
            for key, (u, w) in [
                ("vec_vx", (st.vx, 0.0)),
                ("vec_vy", (0.0, st.vy)),
                ("vec_v", (st.vx, st.vy)),
            ]:
                q = self.artists[key]
                q.set_offsets([[x_pos, y_pos]])
                q.set_UVC([u], [w])
            dx_v, dy_v = st.vx / self.v_scale, st.vy / self.v_scale
            self.artists["proj_h"].set_data([x_pos, x_pos + dx_v], [y_pos + dy_v, y_pos + dy_v])
            self.artists["proj_v"].set_data([x_pos + dx_v, x_pos + dx_v], [y_pos, y_pos + dy_v])

        # Stroboscopic Markers
        if self.config.strobe_enabled and not preview and st.t > 0:
            dt_s = max(self.config.strobe_dt, 0.05)
            n_marks = int(math.floor(st.t / dt_s + 1e-6))
            s_xs, s_hs = [], []
            px_x, px_y = [], []
            py_x, py_y = [], []
            x_left = self.ax.get_xlim()[0]
            for k in range(n_marks + 1):
                tk = min(k * dt_s, s_a.t_flight)
                sk = model_a.state_at(p_a, tk)
                xk = self.x_anchor_a if self.is_1d else sk.x
                s_xs.append(xk)
                s_hs.append(sk.h)
                if self.config.strobe_projections:
                    px_x.extend([xk, xk, np.nan])
                    px_y.extend([0.0, sk.h, np.nan])
                    py_x.extend([0.0 if not self.is_1d else x_left * 0.3, xk, np.nan])
                    py_y.extend([sk.h, sk.h, np.nan])
            self.artists["strobe_dots"].set_data(s_xs, s_hs)
            self.artists["strobe_proj_x"].set_data(px_x, px_y)
            self.artists["strobe_proj_y"].set_data(py_x, py_y)
        else:
            self.artists["strobe_dots"].set_data([], [])
            self.artists["strobe_proj_x"].set_data([], [])
            self.artists["strobe_proj_y"].set_data([], [])

        # Peak Highlight Badge (preserves exact highlight at PEAK!)
        peak_dot = self.artists["peak_dot"]
        peak_text = self.artists["peak_text"]
        if (
            not preview
            and not masked
            and s_a.t_peak is not None
            and st.t >= s_a.t_peak - 1e-4
        ):
            px = self.x_anchor_a if self.is_1d else s_a.x_peak
            peak_dot.set_data([px], [s_a.h_max])
            y_span = self.ax.get_ylim()[1] - self.ax.get_ylim()[0]
            peak_text.set_position((px, s_a.h_max + y_span * 0.04))
            peak_text.set_text(
                f"{tr.t('peak_badge')}: h_max = {s_a.h_max:.1f} m\n"
                f"v_y = 0, t_up = {s_a.t_peak:.2f} s"
            )
            peak_text.set_visible(True)
        else:
            peak_dot.set_data([], [])
            peak_text.set_visible(False)

        # Impact Highlight Badge (preserves exact highlight at IMPACT!)
        impact_dot = self.artists["impact_dot"]
        impact_text = self.artists["impact_text"]
        if not preview and st.at_impact:
            ix = self.x_anchor_a if self.is_1d else s_a.x_impact
            impact_dot.set_data([ix], [0.0])
            y_span = self.ax.get_ylim()[1] - self.ax.get_ylim()[0]
            impact_text.set_position((ix, y_span * 0.09))
            if self.is_1d:
                impact_text.set_text(
                    f"{tr.t('impact_badge')}\n"
                    f"t_f = {s_a.t_flight:.2f} s\n"
                    f"|v_max| = {s_a.v_impact:.1f} m/s"
                )
            else:
                r_sym = "d" if p_a.motion_type == MotionType.HORIZONTAL_THROW else "R"
                impact_text.set_text(
                    f"{tr.t('impact_badge')}\n"
                    f"{r_sym} = {s_a.x_impact:.1f} m, T = {s_a.t_flight:.2f} s\n"
                    f"|v_max| = {s_a.v_impact:.1f} m/s"
                )
            impact_text.set_visible(True)
        else:
            impact_dot.set_data([], [])
            impact_text.set_visible(False)

        # Comparison Body B update
        st_b: StateAtTime | None = None
        if self.config.comparison_params is not None and self.summary_b is not None:
            p_b = self.config.comparison_params
            model_b = get_model(p_b.motion_type)
            st_b = model_b.state_at(p_b, t)
            is_b_1d_only = p_b.motion_type in (MotionType.FREE_FALL, MotionType.VERTICAL_THROW)
            xb = self.x_anchor_b if self.is_1d else (0.0 if is_b_1d_only else st_b.x)
            self.artists["ball_b"].set_data([xb], [st_b.h])
            if not preview and not self.is_1d:
                mask_b = self.t_arr_b <= st_b.t + 1e-6
                if is_b_1d_only:
                    xs_b = np.full(int(np.sum(mask_b)) + 1, 0.0)
                else:
                    xs_b = np.append(self.x_arr_b[mask_b], st_b.x)
                hs_b = np.append(self.h_arr_b[mask_b], st_b.h)
                self.artists["traj_b"].set_data(xs_b, hs_b)
            else:
                self.artists["traj_b"].set_data([], [])

        # Live Text Panel
        if "live_text" in self.artists:
            self.artists["live_text"].set_text(
                self._format_live_readout(st, st_b, paused, preview, masked)
            )

        # Synchronized Kinematic & Energy Graphs
        self._update_graph_panels(st, preview)

        return st

    def _update_graph_panels(self, st: StateAtTime, preview: bool) -> None:
        if "graph_h_curve" in self.artists:
            if preview:
                self.artists["graph_h_curve"].set_data([], [])
                self.artists["graph_h_pt"].set_data([0.0], [st.h])
            else:
                m = self.t_arr_a <= st.t + 1e-6
                self.artists["graph_h_curve"].set_data(
                    np.append(self.t_arr_a[m], st.t), np.append(self.h_arr_a[m], st.h)
                )
                self.artists["graph_h_pt"].set_data([st.t], [st.h])

        if "graph_v_curve" in self.artists:
            if preview:
                self.artists["graph_v_curve"].set_data([], [])
                self.artists["graph_v_pt"].set_data([0.0], [st.vy])
            else:
                m = self.t_arr_a <= st.t + 1e-6
                self.artists["graph_v_curve"].set_data(
                    np.append(self.t_arr_a[m], st.t), np.append(self.vy_arr_a[m], st.vy)
                )
                self.artists["graph_v_pt"].set_data([st.t], [st.vy])

        if "energy_bars" in self.artists:
            vals = [st.ek, st.ep, st.em]
            bars = self.artists["energy_bars"]
            labels = self.artists["energy_labels"]
            for bar, lbl, val in zip(bars, labels, vals, strict=True):
                bar.set_height(val)
                lbl.set_position((bar.get_x() + bar.get_width() / 2.0, val + max(st.em * 0.02, 0.5)))
                lbl.set_text(f"{val:.0f} J")

    def _format_live_readout(
        self,
        st: StateAtTime,
        st_b: StateAtTime | None,
        paused: bool,
        preview: bool,
        masked: bool,
    ) -> str:
        assert self.config is not None and self.summary_a is not None
        tr = self.tr
        p_a = self.config.params
        s_a = self.summary_a

        if preview:
            status = tr.t("phase_ready")
        elif paused and not st.at_peak and not st.at_impact:
            status = tr.t("phase_paused")
        else:
            phase_map = {
                "falling": tr.t("phase_falling"),
                "rising": tr.t("phase_rising"),
                "peak": tr.t("phase_peak_vy") if not self.is_1d else tr.t("phase_peak"),
                "in_flight": tr.t("phase_in_flight"),
                "impact": tr.t("phase_impact"),
            }
            prefix = f"[{tr.t('phase_paused')}] " if paused else ""
            status = prefix + phase_map.get(st.phase_key, st.phase_key)

        hide_answers = preview or masked
        t_ref = "???" if hide_answers else f"{s_a.t_flight:.2f} s"
        hmax_ref = "???" if hide_answers else f"{s_a.h_max:.1f} m"
        r_ref = "???" if hide_answers else f"{s_a.x_impact:.1f} m"
        vmax_ref = "???" if hide_answers else f"{s_a.v_impact:.1f} m/s"

        lines = [f"{tr.t('status_label')}: {status}"]
        if self.is_1d:
            lines.append(f"t    = {st.t:5.2f} s   (T = {t_ref})")
            lines.append(f"h(t) = {st.h:5.2f} m   (h_max = {hmax_ref})")
            lines.append(f"v(t) = {st.vy:+6.2f} m/s (|v_max| = {vmax_ref})")
            lines.append(f"g    = {p_a.g:5.2f} m/s²")
        else:
            r_sym = "d" if p_a.motion_type == MotionType.HORIZONTAL_THROW else "R"
            lines.append(f"t    = {st.t:5.2f} s   (T = {t_ref})")
            lines.append(f"x, h = {st.x:5.1f} m, {st.h:5.1f} m ({r_sym}={r_ref})")
            lines.append(f"vx   = {st.vx:5.1f} m/s  |  vy = {st.vy:+6.1f} m/s")
            lines.append(f"|v|  = {st.speed:5.1f} m/s  (α={st.angle_deg:+5.1f}°)")

        if st_b is not None and self.summary_b is not None:
            lines.append("─" * 34)
            lines.append(
                f"B: t={st_b.t:4.2f}s | h={st_b.h:5.1f}m | x={st_b.x:5.1f}m"
            )
            lines.append(
                f"   T_B={self.summary_b.t_flight:.2f}s | R_B={self.summary_b.x_impact:.1f}m"
            )

        return "\n".join(lines)
