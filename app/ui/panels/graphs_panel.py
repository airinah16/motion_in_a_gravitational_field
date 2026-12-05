"""Side panel for Mode 4: Synchronized Kinematic & Mechanical Energy Graphs."""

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


class GraphsPanel(QFrame):
    """Toggles synchronized h(t), v_y(t) and Mechanical Energy (Ek, Ep, Em) plots."""

    settings_changed = Signal(bool, bool, float)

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

        self.cb_kinematics = QCheckBox()
        self.cb_kinematics.setChecked(True)
        self.cb_energy = QCheckBox()
        self.cb_energy.setChecked(True)

        self.cb_kinematics.toggled.connect(self._emit)
        self.cb_energy.toggled.connect(self._emit)

        layout.addWidget(self.cb_kinematics)
        layout.addWidget(self.cb_energy)

        mass_row = QHBoxLayout()
        self.mass_lbl = QLabel()
        self.mass_spin = QDoubleSpinBox()
        self.mass_spin.setRange(0.1, 100.0)
        self.mass_spin.setSingleStep(0.5)
        self.mass_spin.setDecimals(1)
        self.mass_spin.setValue(1.0)
        self.mass_spin.valueChanged.connect(self._emit)
        mass_row.addWidget(self.mass_lbl, 1)
        mass_row.addWidget(self.mass_spin)
        layout.addLayout(mass_row)

        self.info_lbl = QLabel()
        self.info_lbl.setObjectName("MutedHint")
        self.info_lbl.setWordWrap(True)
        layout.addWidget(self.info_lbl)

        layout.addStretch()

    def current_settings(self) -> tuple[bool, bool, float]:
        show_k = self.cb_kinematics.isChecked()
        show_e = self.cb_energy.isChecked()
        if not show_k and not show_e:
            show_e = True
            self.cb_energy.setChecked(True)
        return show_k, show_e, float(self.mass_spin.value())

    def _emit(self) -> None:
        show_k, show_e, mass = self.current_settings()
        self.settings_changed.emit(show_k, show_e, mass)

    def retranslate(self) -> None:
        tr = self.tr
        self.title_lbl.setText(tr.t("graphs_panel_title"))
        self.cb_kinematics.setText(tr.t("graphs_show_kinematics"))
        self.cb_energy.setText(tr.t("graphs_show_energy"))
        self.mass_lbl.setText(tr.t("graphs_mass_label"))
        self.info_lbl.setText(tr.t("graphs_info"))
