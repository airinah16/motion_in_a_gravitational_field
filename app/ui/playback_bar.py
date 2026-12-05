"""Native PySide6 playback & step-by-step control toolbar."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from app.i18n import Translator


class PlaybackBar(QFrame):
    """Bottom toolbar with Step -, Play/Pause, Step +, Restart, time slider, and inline speed pills."""

    step_back_clicked = Signal()
    play_pause_clicked = Signal()
    step_forward_clicked = Signal()
    restart_clicked = Signal()
    time_scrubbed = Signal(float)
    speed_changed = Signal(float)

    SLIDER_STEPS = 1000
    SPEED_OPTIONS: tuple[tuple[str, float], ...] = (
        ("0.25x", 0.25),
        ("0.5x", 0.5),
        ("1.0x", 1.0),
        ("2.0x", 2.0),
    )

    def __init__(self, tr: Translator, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.tr = tr
        self.setObjectName("BottomBar")
        self._total_time: float = 1.0
        self._paused: bool = False
        self._syncing_slider: bool = False
        self._speed_buttons: dict[float, QPushButton] = {}
        self._build_ui()
        self.retranslate()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 8, 16, 8)
        outer.setSpacing(6)

        controls_row = QHBoxLayout()
        controls_row.setSpacing(8)

        self.btn_step_back = QPushButton()
        self.btn_play_pause = QPushButton()
        self.btn_play_pause.setObjectName("PrimaryButton")
        self.btn_play_pause.setMinimumWidth(110)
        self.btn_step_forward = QPushButton()
        self.btn_restart = QPushButton()

        self.btn_step_back.clicked.connect(self.step_back_clicked.emit)
        self.btn_play_pause.clicked.connect(self.play_pause_clicked.emit)
        self.btn_step_forward.clicked.connect(self.step_forward_clicked.emit)
        self.btn_restart.clicked.connect(self.restart_clicked.emit)

        controls_row.addWidget(self.btn_step_back)
        controls_row.addWidget(self.btn_play_pause)
        controls_row.addWidget(self.btn_step_forward)
        controls_row.addWidget(self.btn_restart)

        controls_row.addSpacing(10)

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, self.SLIDER_STEPS)
        self.slider.valueChanged.connect(self._on_slider_changed)
        controls_row.addWidget(self.slider, 1)

        self.time_lbl = QLabel("t = 0.00 s / 0.00 s")
        self.time_lbl.setMinimumWidth(140)
        self.time_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.time_lbl.setStyleSheet(
            'font-family: "Consolas", "SF Mono", "DejaVu Sans Mono", monospace; '
            "font-weight: 600; color: #1E293B;"
        )
        controls_row.addWidget(self.time_lbl)

        controls_row.addSpacing(8)

        # Inline segmented speed buttons (never clip off-screen at the bottom edge!)
        self.speed_lbl = QLabel()
        controls_row.addWidget(self.speed_lbl)

        self._speed_group = QButtonGroup(self)
        self._speed_group.setExclusive(True)
        speed_row = QHBoxLayout()
        speed_row.setSpacing(4)
        for label, mult in self.SPEED_OPTIONS:
            btn = QPushButton(label)
            btn.setObjectName("SpeedBtn")
            btn.setCheckable(True)
            if mult == 1.0:
                btn.setChecked(True)
            btn.clicked.connect(lambda _checked=False, m=mult: self.speed_changed.emit(m))
            self._speed_group.addButton(btn)
            self._speed_buttons[mult] = btn
            speed_row.addWidget(btn)
        controls_row.addLayout(speed_row)

        outer.addLayout(controls_row)

        self.hint_lbl = QLabel()
        self.hint_lbl.setObjectName("MutedHint")
        self.hint_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        outer.addWidget(self.hint_lbl)

    def _on_slider_changed(self, value: int) -> None:
        if self._syncing_slider:
            return
        t = (value / self.SLIDER_STEPS) * self._total_time
        self.time_scrubbed.emit(t)

    def set_duration(self, total_time: float) -> None:
        self._total_time = max(total_time, 1e-6)
        self.set_time(0.0)

    def set_time(self, t: float) -> None:
        self._syncing_slider = True
        ratio = max(0.0, min(1.0, t / self._total_time))
        self.slider.setValue(int(round(ratio * self.SLIDER_STEPS)))
        self.time_lbl.setText(f"t = {t:5.2f} s / {self._total_time:5.2f} s")
        self._syncing_slider = False

    def set_paused(self, paused: bool) -> None:
        self._paused = paused
        self._update_play_button_label()

    def _update_play_button_label(self) -> None:
        key = "btn_resume" if self._paused else "btn_pause"
        self.btn_play_pause.setText(self.tr.t(key))

    def retranslate(self) -> None:
        tr = self.tr
        self.btn_step_back.setText(tr.t("btn_step_back"))
        self.btn_step_forward.setText(tr.t("btn_step_forward"))
        self.btn_restart.setText(tr.t("btn_restart"))
        self.speed_lbl.setText(tr.t("speed_label"))
        self.hint_lbl.setText(tr.t("shortcuts_hint"))
        self._update_play_button_label()
