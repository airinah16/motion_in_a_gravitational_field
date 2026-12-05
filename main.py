"""Single entry point for the Motion in a Gravitational Field desktop application."""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

# Isolate from any user-level MPLBACKEND (e.g. TkAgg) before importing matplotlib
os.environ["MPLBACKEND"] = "Agg"

import matplotlib

# Ensure consistent Unicode (Romanian diacritics) & math rendering across Windows, Linux, macOS
matplotlib.rcParams["font.family"] = "sans-serif"
matplotlib.rcParams["font.sans-serif"] = ["DejaVu Sans", "Segoe UI", "Arial"]
matplotlib.rcParams["axes.unicode_minus"] = True

from PySide6.QtWidgets import QApplication  # noqa: E402

from app.export import export_gif, export_png  # noqa: E402
from app.i18n import Translator  # noqa: E402
from app.physics import MotionType, get_model  # noqa: E402
from app.rendering import RenderConfig  # noqa: E402
from app.ui import APP_STYLESHEET, MainWindow  # noqa: E402

CASE_MAP: dict[int, MotionType] = {
    1: MotionType.FREE_FALL,
    2: MotionType.VERTICAL_THROW,
    3: MotionType.HORIZONTAL_THROW,
    4: MotionType.OBLIQUE_THROW,
}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Motion in a Gravitational Field — Interactive 9th Grade Mechanics App"
    )
    parser.add_argument(
        "--case",
        type=int,
        choices=[1, 2, 3, 4],
        default=None,
        help="Optionally jump straight to simulation case 1–4.",
    )
    parser.add_argument(
        "--lang",
        choices=["ro", "en"],
        default="ro",
        help="Initial UI language (default: ro).",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help=argparse.SUPPRESS,
    )
    # Use parse_known_args so macOS Finder's -psn_* flags never abort startup
    args, _unknown = parser.parse_known_args(argv)
    return args


def _run_self_test() -> int:
    """Headless verification used by CI to validate packaged binaries on Windows/Linux/macOS."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication(sys.argv[:1])
    assert isinstance(app, QApplication)
    app.setStyleSheet(APP_STYLESHEET)

    window = MainWindow(initial_lang="ro")
    window.show()
    app.processEvents()

    for mtype in MotionType:
        window.open_motion(mtype)
        window.sim_view.step_forward()
        app.processEvents()

    window.set_language("en")
    app.processEvents()
    window.close()

    with tempfile.TemporaryDirectory() as tmp:
        tr = Translator("ro")
        cfg = RenderConfig(params=get_model(MotionType.OBLIQUE_THROW).default_params())
        gif_path = export_gif(cfg, tr, Path(tmp) / "check.gif", num_frames=10, dpi=80)
        png_path = export_png(cfg, tr, Path(tmp) / "check.png", dpi=100)
        if not gif_path.exists() or gif_path.stat().st_size == 0:
            return 1
        if not png_path.exists() or png_path.stat().st_size == 0:
            return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.self_test:
        return _run_self_test()

    app = QApplication(sys.argv)
    app.setApplicationName("Gravitational Motion")
    app.setStyleSheet(APP_STYLESHEET)

    window = MainWindow(initial_lang=args.lang)
    if args.case is not None:
        window.open_motion(CASE_MAP[args.case])
    window.showMaximized()
    window.raise_()
    window.activateWindow()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
