"""Side panel for Mode 5: Stroboscopic Motion Markers."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from app.i18n import Translator


class StrobePanel(QFrame):
    """Configures equal-time stroboscopic ghost markers and Ox/Oy drop lines."""

    settings_changed = Signal(float, bool)

    def __init__(self, tr: Translator, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.tr = tr
        self._build_ui()
        self.retranslate()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        self.title_lbl = QLabel()
        self.title_lbl.setObjectName("PanelTitle")
        layout.addWidget(self.title_lbl)

        dt_row = QHBoxLayout()
        self.dt_lbl = QLabel()
        self.dt_spin = QDoubleSpinBox()
        self.dt_spin.setRange(0.1, 3.0)
        self.dt_spin.setSingleStep(0.1)
        self.dt_spin.setDecimals(2)
        self.dt_spin.setValue(0.50)
        self.dt_spin.valueChanged.connect(self._emit)
        dt_row.addWidget(self.dt_lbl, 1)
        dt_row.addWidget(self.dt_spin)
        layout.addLayout(dt_row)

        self.cb_proj = QCheckBox()
        self.cb_proj.setChecked(True)
        self.cb_proj.toggled.connect(self._emit)
        layout.addWidget(self.cb_proj)

        self.info_lbl = QLabel()
        self.info_lbl.setObjectName("MutedHint")
        self.info_lbl.setWordWrap(True)
        layout.addWidget(self.info_lbl)

        layout.addStretch()

    def current_settings(self) -> tuple[float, bool]:
        return float(self.dt_spin.value()), self.cb_proj.isChecked()

    def _emit(self) -> None:
        self.settings_changed.emit(*self.current_settings())

    def retranslate(self) -> None:
        tr = self.tr
        self.title_lbl.setText(tr.t("strobe_panel_title"))
        self.dt_lbl.setText(tr.t("strobe_dt_label"))
        self.cb_proj.setText(tr.t("strobe_show_proj"))
        self.info_lbl.setText(tr.t("strobe_info"))
