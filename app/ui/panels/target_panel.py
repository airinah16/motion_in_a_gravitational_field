"""Side panel for Mode 6: Interactive Target / Problem Checker (Quiz Mode)."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.i18n import Translator
from app.physics import MotionSummary, MotionType


class TargetPanel(QFrame):
    """Lets students enter their calculated answer, place a visual target, and verify."""

    verify_requested = Signal(str, float)

    def __init__(self, tr: Translator, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.tr = tr
        self._motion_type = MotionType.OBLIQUE_THROW
        self._last_eval: tuple[str, float, float] | None = None
        self._build_ui()
        self.retranslate()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        self.title_lbl = QLabel()
        self.title_lbl.setObjectName("PanelTitle")
        layout.addWidget(self.title_lbl)

        self.info_lbl = QLabel()
        self.info_lbl.setObjectName("MutedHint")
        self.info_lbl.setWordWrap(True)
        layout.addWidget(self.info_lbl)

        self.metric_lbl = QLabel()
        self.metric_combo = QComboBox()
        layout.addWidget(self.metric_lbl)
        layout.addWidget(self.metric_combo)

        guess_row = QHBoxLayout()
        self.guess_lbl = QLabel()
        self.guess_spin = QDoubleSpinBox()
        self.guess_spin.setRange(0.0, 2000.0)
        self.guess_spin.setSingleStep(1.0)
        self.guess_spin.setDecimals(2)
        self.guess_spin.setValue(50.0)
        self.guess_spin.setMinimumWidth(90)
        guess_row.addWidget(self.guess_lbl, 1)
        guess_row.addWidget(self.guess_spin)
        layout.addLayout(guess_row)

        self.btn_verify = QPushButton()
        self.btn_verify.setObjectName("PrimaryButton")
        self.btn_verify.setMinimumHeight(36)
        self.btn_verify.clicked.connect(self._on_verify)
        layout.addWidget(self.btn_verify)

        self.result_lbl = QLabel()
        self.result_lbl.setWordWrap(True)
        self.result_lbl.setStyleSheet(
            "background-color: #F1F5F9; border: 1px solid #CBD5E1; "
            "border-radius: 8px; padding: 10px; font-weight: 600;"
        )
        layout.addWidget(self.result_lbl)

        layout.addStretch()

    def configure_for_motion(self, motion_type: MotionType) -> None:
        self._motion_type = motion_type
        self._last_eval = None
        self.metric_combo.clear()
        if motion_type in (MotionType.HORIZONTAL_THROW, MotionType.OBLIQUE_THROW):
            self.metric_combo.addItem("", "range")
        if motion_type in (MotionType.VERTICAL_THROW, MotionType.OBLIQUE_THROW):
            self.metric_combo.addItem("", "h_max")
        self.metric_combo.addItem("", "t_flight")
        self.metric_combo.addItem("", "v_impact")
        self.retranslate()
        self.reset_feedback()

    def current_metric(self) -> str:
        data = self.metric_combo.currentData()
        return str(data) if data is not None else "t_flight"

    def current_guess(self) -> float:
        return float(self.guess_spin.value())

    def _on_verify(self) -> None:
        self.reset_feedback()
        self.verify_requested.emit(self.current_metric(), self.current_guess())

    def reset_feedback(self) -> None:
        self._last_eval = None
        self.result_lbl.setText(self.tr.t("target_result_waiting"))
        self.result_lbl.setStyleSheet(
            "background-color: #F1F5F9; border: 1px solid #CBD5E1; "
            "border-radius: 8px; padding: 10px; color: #334155;"
        )

    def show_evaluation(self, metric: str, guess: float, summary: MotionSummary) -> None:
        exact_map = {
            "range": (summary.x_impact, "m"),
            "h_max": (summary.h_max, "m"),
            "t_flight": (summary.t_flight, "s"),
            "v_impact": (summary.v_impact, "m/s"),
        }
        exact, unit = exact_map[metric]
        self._last_eval = (metric, guess, exact)
        err_pct = abs(guess - exact) / max(abs(exact), 1e-6) * 100.0

        if err_pct <= 2.0:
            key = "target_result_hit"
            bg, border, fg = "#F0FDF4", "#15803D", "#166534"
        elif err_pct <= 10.0:
            key = "target_result_close"
            bg, border, fg = "#FEFCE8", "#CA8A04", "#854D0E"
        else:
            key = "target_result_miss"
            bg, border, fg = "#FEF2F2", "#C53030", "#991B1B"

        self.result_lbl.setText(
            self.tr.t(key, guess=guess, exact=exact, unit=unit, err=err_pct)
        )
        self.result_lbl.setStyleSheet(
            f"background-color: {bg}; border: 1.5px solid {border}; "
            f"border-radius: 8px; padding: 10px; color: {fg}; font-weight: 700;"
        )

    def retranslate(self) -> None:
        tr = self.tr
        self.title_lbl.setText(tr.t("target_panel_title"))
        self.info_lbl.setText(tr.t("target_info"))
        self.metric_lbl.setText(tr.t("target_metric_label"))
        self.guess_lbl.setText(tr.t("target_guess_label"))
        self.btn_verify.setText(tr.t("target_btn_verify"))

        metric_keys = {
            "range": "target_metric_range",
            "h_max": "target_metric_hmax",
            "t_flight": "target_metric_tflight",
            "v_impact": "target_metric_vimpact",
        }
        for i in range(self.metric_combo.count()):
            k = self.metric_combo.itemData(i)
            if k in metric_keys:
                self.metric_combo.setItemText(i, tr.t(metric_keys[k]))

        if self._last_eval is None:
            self.result_lbl.setText(tr.t("target_result_waiting"))
