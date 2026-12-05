"""Headless PySide6 smoke tests verifying all screens, study modes, and controls."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from app.physics import MotionType, StudyMode, VerticalDirection
from app.ui import MainWindow


def _get_app() -> QApplication:
    app = QApplication.instance()
    if app is None:
        return QApplication([])
    assert isinstance(app, QApplication)
    return app


def test_navigation_bilingual_and_all_study_modes() -> None:
    app = _get_app()
    win = MainWindow(initial_lang="ro")
    win.show()
    app.processEvents()

    # Starts on HomeScreen
    assert win.stack.currentWidget() is win.home_screen

    # Open each of the 4 motions
    for mtype in MotionType:
        win.open_motion(mtype)
        assert win.stack.currentWidget() is win.sim_view
        assert not win.sim_view.side_frame.isVisible()  # clean Theoretical mode by default

    # Switch language RO -> EN -> RO
    win.set_language("en")
    assert win.tr.lang == "en"
    win.set_language("ro")
    assert win.tr.lang == "ro"

    # Case 2 Vertical Throw: toggle Downward and Upward
    win.open_motion(MotionType.VERTICAL_THROW)
    assert win.sim_view.dir_container.isVisible()
    win.sim_view.dir_combo.setCurrentIndex(1)  # Downward
    assert win.sim_view._params.direction == VerticalDirection.DOWNWARD
    assert win.sim_view._params.h0 > 0
    win.sim_view.dir_combo.setCurrentIndex(0)  # Upward
    assert win.sim_view._params.direction == VerticalDirection.UPWARD

    # Test Step-by-Step snapping onto PEAK
    win.open_motion(MotionType.OBLIQUE_THROW)
    win.sim_view.toggle_pause()  # pause
    for _ in range(35):
        win.sim_view.step_forward()
        if win.sim_view.renderer.summary_a is not None:
            tp = win.sim_view.renderer.summary_a.t_peak
            if tp is not None and abs(win.sim_view._t - tp) < 1e-6:
                break
    assert win.sim_view.renderer.summary_a is not None
    assert win.sim_view.renderer.summary_a.t_peak is not None
    assert abs(win.sim_view._t - win.sim_view.renderer.summary_a.t_peak) < 1e-6

    # Cycle through every StudyMode in the Options dropdown
    for idx in range(win.sim_view.mode_combo.count()):
        win.sim_view.mode_combo.setCurrentIndex(idx)
        mode = win.sim_view.mode_combo.currentData()
        if mode == StudyMode.THEORETICAL:
            assert not win.sim_view.side_frame.isVisible()
        else:
            assert win.sim_view.side_frame.isVisible()
        if mode == StudyMode.CUSTOM_PARAMS:
            assert win.sim_view._config.preview_only
            win.sim_view.params_panel.btn_run.click()
            assert not win.sim_view._config.preview_only
        if mode == StudyMode.TARGET_QUIZ:
            win.sim_view.target_panel.btn_verify.click()
            assert not win.sim_view._config.target_revealed
            win.sim_view.scrub_to_time(win.sim_view.renderer.total_duration())
            assert win.sim_view._config.target_revealed

    # Verify inline playback speed buttons update simulation speed without any popup
    win.sim_view.playback_bar._speed_buttons[2.0].click()
    assert win.sim_view._speed == 2.0
    win.sim_view.playback_bar._speed_buttons[0.5].click()
    assert win.sim_view._speed == 0.5

    # Verify ExportDialog detects valid screen resolution and writable default directory
    from app.ui.export_dialog import ExportDialog, default_export_directory

    export_dir = default_export_directory()
    assert export_dir.is_dir()

    dlg = ExportDialog(win.sim_view._config, win.tr, current_t=0.0, parent=win)
    assert dlg.res_combo.count() == 4
    assert int(dlg.res_combo.itemData(0)) >= 1280
    dlg.close()

    win.show_home()
    assert win.stack.currentWidget() is win.home_screen
    win.close()


def test_macos_finder_psn_arg_and_self_test() -> None:
    from main import main, parse_args

    # macOS Finder can pass -psn_0_* when launching .app bundles; must not crash argparse
    args = parse_args(["-psn_0_123456", "--lang", "en"])
    assert args.lang == "en"
    assert main(["--self-test"]) == 0
