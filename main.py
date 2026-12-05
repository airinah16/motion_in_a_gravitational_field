"""Single entry point for the Motion in a Gravitational Field desktop application."""

from __future__ import annotations

import argparse
import sys

from PySide6.QtWidgets import QApplication

from app.physics import MotionType
from app.ui import APP_STYLESHEET, MainWindow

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
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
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
