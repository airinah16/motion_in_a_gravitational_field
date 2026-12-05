"""High-DPI Matplotlib mathtext formula banners and suggestive physics sketches for Home Screen cards."""

from __future__ import annotations

import io
import math

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Arc, FancyBboxPatch

from app.physics import MotionType

COLOR_NAVY = "#1B365D"
COLOR_BLUE = "#2563EB"
COLOR_GREEN = "#15803D"
COLOR_RED = "#C53030"
COLOR_TEAL = "#0F5156"
COLOR_AMBER = "#D97706"
COLOR_BG = "#F8FAFC"


def _figure_to_png_bytes(fig: Figure, dpi: int) -> bytes:
    buf = io.BytesIO()
    FigureCanvasAgg(fig)
    fig.savefig(buf, format="png", dpi=dpi, facecolor=fig.get_facecolor())
    return buf.getvalue()


def render_formula_card_png(motion_type: MotionType, dpi: int = 180) -> bytes:
    """Render large, crisp LaTeX-style formulas with true horizontal fraction bars."""
    formula_lines: dict[MotionType, tuple[str, str]] = {
        MotionType.FREE_FALL: (
            r"$h(t) = h_0 - \frac{1}{2}gt^2, \quad v(t) = -gt$",
            r"$t_f = \sqrt{\frac{2h_0}{g}}, \quad |v_{\max}| = \sqrt{2gh_0}$",
        ),
        MotionType.VERTICAL_THROW: (
            r"$h(t) = h_0 \pm v_0 t - \frac{1}{2}gt^2, \quad v(t) = \pm v_0 - gt$",
            r"$h_{\max} = \frac{v_0^2}{2g}, \quad t_{\mathrm{up}} = \frac{v_0}{g}, \quad T = \frac{2v_0}{g}$",
        ),
        MotionType.HORIZONTAL_THROW: (
            r"$x(t) = v_0 t, \quad h(t) = h_0 - \frac{1}{2}gt^2$",
            r"$t_f = \sqrt{\frac{2h_0}{g}}, \quad d = v_0 \sqrt{\frac{2h_0}{g}}$",
        ),
        MotionType.OBLIQUE_THROW: (
            r"$x(t) = v_0\cos\alpha \cdot t, \quad h(t) = v_0\sin\alpha \cdot t - \frac{1}{2}gt^2$",
            r"$h_{\max} = \frac{v_0^2\sin^2\alpha}{2g}, \quad R = \frac{v_0^2\sin 2\alpha}{g}$",
        ),
    }

    line1, line2 = formula_lines[motion_type]
    fig = Figure(figsize=(4.4, 1.65), dpi=dpi)
    fig.patch.set_facecolor("#F1F5FB")
    ax = fig.add_axes((0.0, 0.0, 1.0, 1.0))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    border = FancyBboxPatch(
        (0.015, 0.03),
        0.97,
        0.94,
        boxstyle="round,pad=0.01,rounding_size=0.06",
        facecolor="#F1F5FB",
        edgecolor="#CBD5E1",
        linewidth=1.4,
    )
    ax.add_patch(border)

    ax.text(
        0.5,
        0.71,
        line1,
        fontsize=12.8,
        color=COLOR_NAVY,
        ha="center",
        va="center",
    )
    ax.text(
        0.5,
        0.27,
        line2,
        fontsize=13.2,
        color="#0F172A",
        ha="center",
        va="center",
    )
    return _figure_to_png_bytes(fig, dpi=dpi)


def render_motion_sketch_png(motion_type: MotionType, dpi: int = 180) -> bytes:
    """Render a clean, suggestive textbook-style vector diagram for each motion."""
    fig = Figure(figsize=(3.5, 2.3), dpi=dpi)
    fig.patch.set_facecolor(COLOR_BG)
    ax = fig.add_axes((0.04, 0.06, 0.92, 0.88))
    ax.set_facecolor(COLOR_BG)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_edgecolor("#E2E8F0")
        spine.set_linewidth(1.1)

    if motion_type == MotionType.FREE_FALL:
        _draw_free_fall_sketch(ax)
    elif motion_type == MotionType.VERTICAL_THROW:
        _draw_vertical_throw_sketch(ax)
    elif motion_type == MotionType.HORIZONTAL_THROW:
        _draw_horizontal_throw_sketch(ax)
    else:
        _draw_oblique_throw_sketch(ax)

    return _figure_to_png_bytes(fig, dpi=dpi)


def _draw_gravity(ax, x: float, y_top: float, length: float) -> None:
    ax.annotate(
        "",
        xy=(x, y_top - length),
        xytext=(x, y_top),
        arrowprops={"arrowstyle": "->,head_width=0.28,head_length=0.35", "color": COLOR_RED, "lw": 2.0},
    )
    ax.text(
        x + 0.05,
        y_top - length * 0.5,
        r"$\vec{g}$",
        color=COLOR_RED,
        fontsize=12,
        fontweight="bold",
        va="center",
    )


def _draw_free_fall_sketch(ax) -> None:
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(-0.08, 1.08)

    # Ground and initial height guide
    ax.axhline(0.05, color="#0F172A", linewidth=2.2)
    ax.plot([0.22, 0.72], [0.88, 0.88], color=COLOR_NAVY, linestyle="--", linewidth=1.1, alpha=0.55)
    ax.plot([0.50, 0.50], [0.05, 0.88], color="#94A3B8", linestyle=":", linewidth=1.5)

    # h0 dimension arrow
    ax.annotate(
        "",
        xy=(0.26, 0.88),
        xytext=(0.26, 0.05),
        arrowprops={"arrowstyle": "<->", "color": COLOR_NAVY, "lw": 1.5},
    )
    ax.text(0.21, 0.46, r"$h_0$", color=COLOR_NAVY, fontsize=12.5, fontweight="bold", ha="right", va="center")

    # Accelerating ghost positions (t=0, t1, t2)
    for y_g, alpha in [(0.88, 0.30), (0.77, 0.45)]:
        ax.plot(0.50, y_g, "o", color=COLOR_NAVY, markersize=8, alpha=alpha)
    ax.text(0.55, 0.90, r"$v_0 = 0$", color="#475569", fontsize=10.5, fontweight="bold")

    # Active ball and downward velocity vector
    ax.plot(0.50, 0.48, "o", color=COLOR_NAVY, markersize=11, zorder=6)
    ax.annotate(
        "",
        xy=(0.50, 0.19),
        xytext=(0.50, 0.46),
        arrowprops={"arrowstyle": "->,head_width=0.3,head_length=0.38", "color": COLOR_BLUE, "lw": 2.4},
        zorder=5,
    )
    ax.text(0.55, 0.30, r"$\vec{v}(t)$", color=COLOR_BLUE, fontsize=12, fontweight="bold")

    # Impact halo
    ax.plot(0.50, 0.05, "o", color=COLOR_RED, markersize=12, alpha=0.35)
    _draw_gravity(ax, 0.80, 0.82, 0.28)


def _draw_vertical_throw_sketch(ax) -> None:
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(-0.08, 1.08)

    ax.axhline(0.08, color="#0F172A", linewidth=2.2)
    ax.plot([0.16, 0.78], [0.85, 0.85], color=COLOR_RED, linestyle="--", linewidth=1.2, alpha=0.7)

    # Rising branch (left) and falling branch (right)
    ax.annotate(
        "",
        xy=(0.38, 0.80),
        xytext=(0.38, 0.14),
        arrowprops={"arrowstyle": "->,head_width=0.28,head_length=0.35", "color": COLOR_BLUE, "lw": 2.3},
    )
    ax.text(0.33, 0.42, r"$\vec{v}_0$", color=COLOR_BLUE, fontsize=12, fontweight="bold", ha="right")

    ax.annotate(
        "",
        xy=(0.58, 0.14),
        xytext=(0.58, 0.80),
        arrowprops={"arrowstyle": "->,head_width=0.28,head_length=0.35", "color": COLOR_GREEN, "lw": 2.3},
    )
    ax.text(0.62, 0.42, r"$\vec{v}$", color=COLOR_GREEN, fontsize=12, fontweight="bold", ha="left")

    # Peak arch + dot
    t_arc = np.linspace(0, math.pi, 40)
    ax.plot(0.48 + 0.10 * np.cos(t_arc), 0.80 + 0.05 * np.sin(t_arc), color="#94A3B8", linestyle="--", lw=1.3)
    ax.plot(0.48, 0.85, "o", color=COLOR_RED, markersize=10, zorder=6)
    ax.text(0.48, 0.92, r"$h_{\max}\;(v=0)$", color=COLOR_RED, fontsize=10.5, fontweight="bold", ha="center")

    # Launch ball
    ax.plot(0.38, 0.08, "o", color=COLOR_NAVY, markersize=9, zorder=6)

    # h_max dimension arrow
    ax.annotate(
        "",
        xy=(0.18, 0.85),
        xytext=(0.18, 0.08),
        arrowprops={"arrowstyle": "<->", "color": COLOR_RED, "lw": 1.4},
    )
    ax.text(0.14, 0.46, r"$h_{\max}$", color=COLOR_RED, fontsize=11, fontweight="bold", ha="right", va="center")

    _draw_gravity(ax, 0.82, 0.78, 0.28)


def _draw_horizontal_throw_sketch(ax) -> None:
    ax.set_xlim(-0.08, 1.05)
    ax.set_ylim(-0.15, 1.05)

    # Ground + cliff platform
    ax.axhline(0.06, color="#0F172A", linewidth=2.2)
    ax.fill_between([-0.08, 0.14], 0.06, 0.82, color="#E2E8F0", edgecolor="#94A3B8", linewidth=1.2)

    # Half parabola
    s = np.linspace(0.0, 1.0, 80)
    xs = 0.14 + 0.70 * s
    hs = 0.82 - 0.76 * (s**2)
    ax.plot(xs, hs, color=COLOR_NAVY, linewidth=2.4)

    # Launch vector v0
    ax.plot(0.14, 0.82, "o", color=COLOR_NAVY, markersize=7, zorder=6)
    ax.annotate(
        "",
        xy=(0.37, 0.82),
        xytext=(0.14, 0.82),
        arrowprops={"arrowstyle": "->,head_width=0.28,head_length=0.35", "color": COLOR_BLUE, "lw": 2.2},
    )
    ax.text(0.26, 0.87, r"$\vec{v}_0$", color=COLOR_BLUE, fontsize=11.5, fontweight="bold", ha="center")

    # Mid-flight ball with vx, vy, v resultant
    idx = 44
    bx, bh = float(xs[idx]), float(hs[idx])
    ax.plot(bx, bh, "o", color=COLOR_NAVY, markersize=10, zorder=6)
    ax.annotate("", xy=(bx + 0.18, bh), xytext=(bx, bh),
                arrowprops={"arrowstyle": "->", "color": COLOR_BLUE, "lw": 1.8})
    ax.annotate("", xy=(bx, bh - 0.22), xytext=(bx, bh),
                arrowprops={"arrowstyle": "->", "color": COLOR_GREEN, "lw": 1.8})
    ax.annotate("", xy=(bx + 0.18, bh - 0.22), xytext=(bx, bh),
                arrowprops={"arrowstyle": "->", "color": COLOR_RED, "lw": 2.1})
    ax.plot([bx + 0.18, bx + 0.18], [bh, bh - 0.22], ":", color="#64748B", lw=1.0)
    ax.plot([bx, bx + 0.18], [bh - 0.22, bh - 0.22], ":", color="#64748B", lw=1.0)

    # h0 and range d arrows
    ax.text(0.03, 0.44, r"$h_0$", color=COLOR_NAVY, fontsize=11.5, fontweight="bold", ha="center")
    ax.annotate(
        "",
        xy=(0.84, -0.05),
        xytext=(0.14, -0.05),
        arrowprops={"arrowstyle": "<->", "color": COLOR_TEAL, "lw": 1.5},
    )
    ax.text(0.49, -0.11, r"$d$", color=COLOR_TEAL, fontsize=12, fontweight="bold", ha="center", va="center")
    ax.plot(0.84, 0.06, "o", color=COLOR_RED, markersize=10, alpha=0.38)

    _draw_gravity(ax, 0.88, 0.85, 0.26)


def _draw_oblique_throw_sketch(ax) -> None:
    ax.set_xlim(-0.06, 1.08)
    ax.set_ylim(-0.16, 1.06)

    ax.axhline(0.06, color="#0F172A", linewidth=2.2)

    # Reference 45° trajectory (wider, amber dotted)
    s = np.linspace(0.0, 1.0, 90)
    x_ref = 0.06 + 0.86 * s
    h_ref = 0.06 + 4.0 * 0.58 * s * (1.0 - s)
    ax.plot(x_ref, h_ref, color=COLOR_AMBER, linestyle=":", linewidth=1.6, alpha=0.85)
    ax.text(0.84, 0.36, r"$45^\circ$", color=COLOR_AMBER, fontsize=9.5, fontweight="bold")

    # Main 60° parabola
    x_main = 0.06 + 0.72 * s
    h_main = 0.06 + 4.0 * 0.78 * s * (1.0 - s)
    ax.plot(x_main, h_main, color=COLOR_NAVY, linewidth=2.4)

    # Launch vector v0 + angle alpha arc
    ax.annotate(
        "",
        xy=(0.24, 0.46),
        xytext=(0.06, 0.06),
        arrowprops={"arrowstyle": "->,head_width=0.28,head_length=0.35", "color": COLOR_BLUE, "lw": 2.3},
    )
    ax.text(0.10, 0.35, r"$\vec{v}_0$", color=COLOR_BLUE, fontsize=12, fontweight="bold")
    arc = Arc((0.06, 0.06), 0.24, 0.24, angle=0, theta1=0, theta2=63, color=COLOR_BLUE, lw=1.4)
    ax.add_patch(arc)
    ax.text(0.20, 0.14, r"$\alpha$", color=COLOR_BLUE, fontsize=11.5, fontweight="bold")

    # Peak highlight
    px, ph = 0.42, 0.84
    ax.plot(px, ph, "o", color=COLOR_RED, markersize=10, zorder=6)
    ax.plot([px, px], [0.06, ph], color=COLOR_RED, linestyle="--", linewidth=1.2, alpha=0.75)
    ax.text(px + 0.03, 0.44, r"$h_{\max}$", color=COLOR_RED, fontsize=10.5, fontweight="bold")
    ax.text(px, 0.91, r"$v_y = 0$", color=COLOR_RED, fontsize=10, fontweight="bold", ha="center")

    # Range R arrow
    ax.annotate(
        "",
        xy=(0.78, -0.05),
        xytext=(0.06, -0.05),
        arrowprops={"arrowstyle": "<->", "color": COLOR_TEAL, "lw": 1.6},
    )
    ax.text(0.42, -0.11, r"$R$", color=COLOR_TEAL, fontsize=12, fontweight="bold", ha="center", va="center")
    ax.plot(0.78, 0.06, "o", color=COLOR_TEAL, markersize=10, alpha=0.40)

    _draw_gravity(ax, 0.92, 0.88, 0.26)
