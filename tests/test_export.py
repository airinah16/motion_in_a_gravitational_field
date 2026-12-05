"""Tests for off-screen GIF and high-DPI PNG media export."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from app.export import (
    ExportCancelledError,
    build_gif_schedule,
    compute_export_geometry,
    export_gif,
    export_png,
)
from app.i18n import Translator
from app.physics import MotionType, get_model
from app.rendering import RenderConfig, render_formula_card_png, render_motion_sketch_png


def test_cancelled_export_leaves_no_partial_or_tmp_files(tmp_path: Path) -> None:
    tr = Translator("ro")
    cfg = RenderConfig(params=get_model(MotionType.FREE_FALL).default_params())
    dest = tmp_path / "cancelled.gif"
    calls = 0

    def cancel_after_two() -> bool:
        nonlocal calls
        calls += 1
        return calls > 2

    with pytest.raises(ExportCancelledError):
        export_gif(cfg, tr, dest, num_frames=15, dpi=72, cancel_check=cancel_after_two)

    assert not dest.exists()
    assert list(tmp_path.glob("*.tmp")) == []


def test_export_geometry_hits_full_hd_and_qhd() -> None:
    figsize, dpi = compute_export_geometry(plot_only=False, target_width=1920)
    assert round(figsize[0] * dpi) == 1920
    assert round(figsize[1] * dpi) == 1080

    figsize_qhd, dpi_qhd = compute_export_geometry(plot_only=False, target_width=2560)
    assert abs(round(figsize_qhd[0] * dpi_qhd) - 2560) <= 12


def test_home_card_formulas_and_sketches_render_cleanly() -> None:
    import io

    for mtype in MotionType:
        f_bytes = render_formula_card_png(mtype, dpi=120)
        s_bytes = render_motion_sketch_png(mtype, dpi=120)
        with Image.open(io.BytesIO(f_bytes)) as f_img:
            assert f_img.format == "PNG"
            assert f_img.width >= 400
        with Image.open(io.BytesIO(s_bytes)) as s_img:
            assert s_img.format == "PNG"
            assert s_img.width >= 300


def test_gif_schedule_preserves_peak_and_impact_holds() -> None:
    cfg = RenderConfig(params=get_model(MotionType.OBLIQUE_THROW).default_params())
    sched = build_gif_schedule(cfg, num_frames=40, frame_ms=50, peak_hold_ms=800, impact_hold_ms=1000)
    durations = [d for _, d in sched]
    assert 800 in durations
    assert durations[-1] == 1000


def test_export_gif_complete_and_plot_only(tmp_path: Path) -> None:
    tr = Translator("ro")
    params = get_model(MotionType.HORIZONTAL_THROW).default_params()

    # Complete view
    out_complete = tmp_path / "horizontal_complete.gif"
    export_gif(
        RenderConfig(params=params, plot_only=False),
        tr,
        out_complete,
        num_frames=16,
        dpi=72,
    )
    assert out_complete.exists()
    with Image.open(out_complete) as img:
        assert img.format == "GIF"
        assert getattr(img, "n_frames", 1) >= 16

    # Plot-only view
    out_plot = tmp_path / "horizontal_plot.gif"
    export_gif(
        RenderConfig(params=params, plot_only=True),
        tr,
        out_plot,
        num_frames=12,
        dpi=72,
    )
    assert out_plot.exists()
    with Image.open(out_plot) as img:
        assert img.format == "GIF"
        assert getattr(img, "n_frames", 1) >= 12


def test_export_png_lesson_sheet(tmp_path: Path) -> None:
    tr = Translator("en")
    params = get_model(MotionType.OBLIQUE_THROW).default_params()
    out_png = tmp_path / "oblique_sheet.png"
    export_png(
        RenderConfig(params=params, strobe_enabled=True, strobe_dt=0.5),
        tr,
        out_png,
        dpi=150,
    )
    assert out_png.exists()
    with Image.open(out_png) as img:
        assert img.format == "PNG"
        assert img.width > 1000
