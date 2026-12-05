"""Top-level QMainWindow managing QStackedWidget navigation and global shortcuts."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QApplication,
    QLineEdit,
    QMainWindow,
    QStackedWidget,
)

from app.i18n import Translator
from app.physics import MotionType
from app.ui.home_screen import HomeScreen
from app.ui.simulation_view import SimulationView


class MainWindow(QMainWindow):
    """Unified single-window application with Home Screen and Simulation Workspace."""

    def __init__(self, initial_lang: str = "ro") -> None:
        super().__init__()
        self.tr = Translator(initial_lang)
        self.setMinimumSize(860, 540)
        self._fit_and_center_on_screen()

        self.stack = QStackedWidget()
        self.home_screen = HomeScreen(self.tr)
        self.sim_view = SimulationView(self.tr)

        self.stack.addWidget(self.home_screen)  # index 0
        self.stack.addWidget(self.sim_view)     # index 1
        self.setCentralWidget(self.stack)

        self.home_screen.motion_selected.connect(self.open_motion)
        self.home_screen.language_changed.connect(self.set_language)
        self.sim_view.back_requested.connect(self.show_home)
        self.sim_view.language_changed.connect(self.set_language)

        self._setup_shortcuts()
        self._retranslate()

    def _fit_and_center_on_screen(self) -> None:
        """Size and center the window safely within available screen bounds (handles OS DPI scaling)."""
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            self.resize(1180, 680)
            return
        avail = screen.availableGeometry()
        w = min(1280, max(860, int(avail.width() * 0.90)))
        h = min(760, max(540, int(avail.height() * 0.88)))
        self.resize(w, h)
        x = avail.x() + max(0, (avail.width() - w) // 2)
        y = avail.y() + max(0, (avail.height() - h) // 2)
        self.move(x, y)

    def _setup_shortcuts(self) -> None:
        # Simulation playback shortcuts (window-wide so widget focus never breaks them)
        self._bind_key(Qt.Key.Key_Space, self._on_space)
        self._bind_key(Qt.Key.Key_Right, self._on_right)
        self._bind_key(Qt.Key.Key_Left, self._on_left)
        self._bind_key(Qt.Key.Key_R, self._on_r)
        self._bind_key(Qt.Key.Key_Escape, self._on_escape)

        # Home screen quick number selection (1-4)
        self._bind_key(Qt.Key.Key_1, lambda: self._on_home_number(MotionType.FREE_FALL))
        self._bind_key(Qt.Key.Key_2, lambda: self._on_home_number(MotionType.VERTICAL_THROW))
        self._bind_key(Qt.Key.Key_3, lambda: self._on_home_number(MotionType.HORIZONTAL_THROW))
        self._bind_key(Qt.Key.Key_4, lambda: self._on_home_number(MotionType.OBLIQUE_THROW))

    def _bind_key(self, key: Qt.Key, callback) -> None:
        sc = QShortcut(QKeySequence(key), self)
        sc.setContext(Qt.ShortcutContext.WindowShortcut)
        sc.activated.connect(callback)

    @staticmethod
    def _editing_input_widget() -> bool:
        fw = QApplication.focusWidget()
        return isinstance(fw, (QAbstractSpinBox, QLineEdit))

    def _in_simulation(self) -> bool:
        return self.stack.currentWidget() is self.sim_view

    def _on_space(self) -> None:
        if self._in_simulation() and not self._editing_input_widget():
            self.sim_view.toggle_pause()

    def _on_right(self) -> None:
        if self._in_simulation() and not self._editing_input_widget():
            self.sim_view.step_forward()

    def _on_left(self) -> None:
        if self._in_simulation() and not self._editing_input_widget():
            self.sim_view.step_back()

    def _on_r(self) -> None:
        if self._in_simulation() and not self._editing_input_widget():
            self.sim_view.restart_animation()

    def _on_escape(self) -> None:
        if self._in_simulation():
            self.sim_view.stop_playback()
            self.show_home()

    def _on_home_number(self, mtype: MotionType) -> None:
        if not self._in_simulation():
            self.open_motion(mtype)

    def open_motion(self, motion_type: MotionType) -> None:
        self.stack.setCurrentWidget(self.sim_view)
        self.sim_view.load_motion(motion_type)

    def show_home(self) -> None:
        self.sim_view.stop_playback()
        self.stack.setCurrentWidget(self.home_screen)

    def set_language(self, lang: str) -> None:
        self.tr.set_lang(lang)
        self._retranslate()

    def _retranslate(self) -> None:
        self.setWindowTitle(self.tr.t("app_title"))
        self.home_screen.retranslate()
        self.sim_view.retranslate()

    def closeEvent(self, event: QCloseEvent) -> None:
        self.sim_view.stop_playback()
        super().closeEvent(event)
