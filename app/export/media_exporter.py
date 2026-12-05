"""Off-screen GIF and high-DPI PNG exporter using Matplotlib Agg + Pillow."""

from __future__ import annotations

import os
import uuid
from collections.abc import Callable
from pathlib import Path

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from PIL import Image

from app.i18n import Translator
from app.physics import get_model
from app.rendering import RenderConfig, SceneRenderer


class ExportCancelledError(RuntimeError):
    """Raised when the user cancels an in-progress media export."""


def compute_export_geometry(
    plot_only: bool,
    target_width: int | None = None,
    dpi: int | None = None,
    default_width: int = 1920,
) -> tuple[tuple[float, float], int]:
    """Compute logical figsize and DPI to hit crisp target pixel width without shrinking fonts."""
    figsize = (9.6, 6.0) if plot_only else (12.0, 6.75)
    if dpi is not None:
        return figsize, max(60, int(dpi))
    width_px = max(960, int(target_width if target_width is not None else default_width))
    computed_dpi = max(100, int(round(width_px / figsize[0])))
    return figsize, computed_dpi


def build_gif_schedule(
    config: RenderConfig,
    num_frames: int = 85,
    frame_ms: int = 50,
    peak_hold_ms: int = 850,
    impact_hold_ms: int = 1100,
) -> list[tuple[float, int]]:
    """Build (time, duration_ms) pairs with compact single-frame holds at PEAK and IMPACT."""
    model_a = get_model(config.params.motion_type)
    summary_a = model_a.summary(config.params)
    t_total = summary_a.t_flight
    if config.comparison_params is not None:
        summary_b = get_model(config.comparison_params.motion_type).summary(
            config.comparison_params
        )
        t_total = max(t_total, summary_b.t_flight)

    t_peak = summary_a.t_peak
    schedule: list[tuple[float, int]] = []

    if t_peak is not None and 0.0 < t_peak < t_total:
        n_up = max(12, int(round(num_frames * (t_peak / t_total))))
        n_down = max(12, num_frames - n_up)
        for t_val in np.linspace(0.0, t_peak, n_up, endpoint=False):
            schedule.append((float(t_val), frame_ms))
        schedule.append((t_peak, peak_hold_ms))
        for t_val in np.linspace(t_peak, t_total, n_down, endpoint=False)[1:]:
            schedule.append((float(t_val), frame_ms))
        schedule.append((t_total, impact_hold_ms))
    else:
        for t_val in np.linspace(0.0, t_total, max(20, num_frames), endpoint=False):
            schedule.append((float(t_val), frame_ms))
        schedule.append((t_total, impact_hold_ms))

    return schedule


def export_gif(
    config: RenderConfig,
    tr: Translator,
    output_path: str | Path,
    num_frames: int = 85,
    fps: int = 20,
    dpi: int | None = None,
    target_width: int | None = None,
    peak_hold_ms: int = 850,
    impact_hold_ms: int = 1100,
    progress_callback: Callable[[int, int], None] | None = None,
    cancel_check: Callable[[], bool] | None = None,
) -> Path:
    """Render a completely clean, high-resolution animated GIF off-screen (zero UI buttons)."""
    export_cfg = RenderConfig(
        params=config.params,
        comparison_params=config.comparison_params,
        preview_only=False,
        plot_only=config.plot_only,
        show_graphs=config.show_graphs and not config.plot_only,
        show_kinematics=config.show_kinematics,
        show_energy=config.show_energy,
        strobe_enabled=config.strobe_enabled,
        strobe_dt=config.strobe_dt,
        strobe_projections=config.strobe_projections,
        target_metric=None,
        target_guess=None,
        target_revealed=True,
    )

    frame_ms = max(25, int(round(1000.0 / max(fps, 1))))
    schedule = build_gif_schedule(
        export_cfg,
        num_frames=num_frames,
        frame_ms=frame_ms,
        peak_hold_ms=peak_hold_ms,
        impact_hold_ms=impact_hold_ms,
    )
    total = len(schedule)

    # Cap GIF width sensibly at 2560px to keep encoding responsive even on 4K displays
    effective_width = min(target_width, 2560) if target_width is not None else None
    figsize, resolved_dpi = compute_export_geometry(
        export_cfg.plot_only,
        target_width=effective_width,
        dpi=dpi,
        default_width=1920,
    )
    fig = Figure(figsize=figsize, dpi=resolved_dpi)
    canvas = FigureCanvasAgg(fig)
    renderer = SceneRenderer()
    renderer.configure(fig, export_cfg, tr)

    frames: list[Image.Image] = []
    durations: list[int] = []

    for idx, (t_val, dur_ms) in enumerate(schedule):
        if cancel_check is not None and cancel_check():
            raise ExportCancelledError("GIF export was cancelled by the user.")

        renderer.draw_at_time(t_val, paused=False)
        canvas.draw()
        rgba = np.asarray(canvas.buffer_rgba())
        img_rgb = Image.fromarray(rgba[:, :, :3], mode="RGB")
        frames.append(img_rgb.quantize(colors=256, method=Image.Quantize.FASTOCTREE))
        durations.append(dur_ms)

        if progress_callback is not None:
            progress_callback(idx + 1, total)

    dest = Path(output_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp_dest = dest.with_name(f".{dest.name}.{uuid.uuid4().hex[:8]}.tmp")
    try:
        frames[0].save(
            tmp_dest,
            format="GIF",
            save_all=True,
            append_images=frames[1:],
            duration=durations,
            loop=0,
            optimize=True,
        )
        os.replace(tmp_dest, dest)
    finally:
        if tmp_dest.exists():
            tmp_dest.unlink(missing_ok=True)
    return dest


def export_png(
    config: RenderConfig,
    tr: Translator,
    output_path: str | Path,
    t: float | None = None,
    dpi: int | None = None,
    target_width: int | None = None,
) -> Path:
    """Render a crisp high-resolution PNG lesson sheet off-screen (zero UI buttons)."""
    export_cfg = RenderConfig(
        params=config.params,
        comparison_params=config.comparison_params,
        preview_only=False,
        plot_only=config.plot_only,
        show_graphs=config.show_graphs and not config.plot_only,
        show_kinematics=config.show_kinematics,
        show_energy=config.show_energy,
        strobe_enabled=config.strobe_enabled,
        strobe_dt=config.strobe_dt,
        strobe_projections=config.strobe_projections,
        target_metric=config.target_metric,
        target_guess=config.target_guess,
        target_revealed=True,
    )

    figsize, resolved_dpi = compute_export_geometry(
        export_cfg.plot_only,
        target_width=target_width,
        dpi=dpi,
        default_width=2560,
    )
    fig = Figure(figsize=figsize, dpi=resolved_dpi)
    canvas = FigureCanvasAgg(fig)
    renderer = SceneRenderer()
    renderer.configure(fig, export_cfg, tr)

    target_t = renderer.total_duration() if t is None else t
    renderer.draw_at_time(target_t, paused=False)
    canvas.draw()

    dest = Path(output_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp_dest = dest.with_name(f".{dest.name}.{uuid.uuid4().hex[:8]}.tmp")
    try:
        fig.savefig(tmp_dest, format="png", dpi=resolved_dpi, facecolor="#FFFFFF")
        os.replace(tmp_dest, dest)
    finally:
        if tmp_dest.exists():
            tmp_dest.unlink(missing_ok=True)
    return dest
