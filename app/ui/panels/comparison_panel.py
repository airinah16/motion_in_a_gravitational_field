"""Side panel for Mode 3: Parallel Comparison of 2 Trajectories."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.i18n import Translator
from app.physics import (
    MotionType,
    SimulationParams,
    VerticalDirection,
    get_model,
)


class ComparisonPanel(QFrame):
    """Lets students compare two simultaneous trajectories (presets or custom B)."""

    comparison_requested = Signal(SimulationParams, SimulationParams)

    def __init__(self, tr: Translator, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.tr = tr
        self._base_params: SimulationParams = get_model(MotionType.OBLIQUE_THROW).default_params()
        self._syncing = False
        self._build_ui()
        self.retranslate()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        self.title_lbl = QLabel()
        self.title_lbl.setObjectName("PanelTitle")
        layout.addWidget(self.title_lbl)

        self.preset_lbl = QLabel()
        self.preset_combo = QComboBox()
        for key in ("complementary", "independence", "earth_moon", "custom"):
            self.preset_combo.addItem("", key)
        self.preset_combo.currentIndexChanged.connect(self._on_preset_changed)
        layout.addWidget(self.preset_lbl)
        layout.addWidget(self.preset_combo)

        # Trajectory B customizer box
        self.box_b = QGroupBox()
        b_lay = QVBoxLayout(self.box_b)
        b_lay.setSpacing(6)

        self.b_h0_lbl, self.b_h0_spin = self._add_spin(b_lay, 0.0, 250.0, 45.0, 1)
        self.b_v0_lbl, self.b_v0_spin = self._add_spin(b_lay, 0.0, 80.0, 30.0, 1)
        self.b_alpha_lbl, self.b_alpha_spin = self._add_spin(b_lay, 5.0, 85.0, 30.0, 1)
        self.b_g_lbl, self.b_g_spin = self._add_spin(b_lay, 0.5, 30.0, 10.0, 2)
        layout.addWidget(self.box_b)

        self.btn_apply = QPushButton()
        self.btn_apply.setObjectName("SuccessButton")
        self.btn_apply.setMinimumHeight(36)
        self.btn_apply.clicked.connect(self._emit_current)
        layout.addWidget(self.btn_apply)

        layout.addStretch()

    @staticmethod
    def _add_spin(
        parent_layout: QVBoxLayout, mn: float, mx: float, val: float, dec: int
    ) -> tuple[QLabel, QDoubleSpinBox]:
        row = QHBoxLayout()
        lbl = QLabel()
        spin = QDoubleSpinBox()
        spin.setRange(mn, mx)
        spin.setDecimals(dec)
        spin.setValue(val)
        spin.setMinimumWidth(80)
        row.addWidget(lbl, 1)
        row.addWidget(spin)
        parent_layout.addLayout(row)
        return lbl, spin

    def configure_for_motion(self, base_params: SimulationParams) -> tuple[SimulationParams, SimulationParams]:
        """Select the most pedagogically relevant comparison preset for the active motion."""
        self._base_params = base_params
        self._syncing = True
        mt = base_params.motion_type
        if mt == MotionType.OBLIQUE_THROW:
            self._select_preset("complementary")
        elif mt in (MotionType.FREE_FALL, MotionType.HORIZONTAL_THROW):
            self._select_preset("independence")
        else:
            self._select_preset("earth_moon")
        self._syncing = False
        return self.build_pair()

    def _select_preset(self, key: str) -> None:
        for i in range(self.preset_combo.count()):
            if self.preset_combo.itemData(i) == key:
                self.preset_combo.setCurrentIndex(i)
                break
        self._sync_spinboxes_for_preset(key)

    def _on_preset_changed(self) -> None:
        if self._syncing:
            return
        key = self.preset_combo.currentData()
        self._sync_spinboxes_for_preset(key)
        self._emit_current()

    def _sync_spinboxes_for_preset(self, key: str) -> None:
        pa, pb = self._preset_pair(key)
        self._syncing = True
        self.b_h0_spin.setValue(pb.h0)
        self.b_v0_spin.setValue(pb.v0)
        self.b_alpha_spin.setValue(pb.alpha_deg)
        self.b_g_spin.setValue(pb.g)

        is_custom = key == "custom"
        self.box_b.setEnabled(is_custom)
        mt = pb.motion_type
        self.b_v0_lbl.setVisible(mt != MotionType.FREE_FALL)
        self.b_v0_spin.setVisible(mt != MotionType.FREE_FALL)
        self.b_alpha_lbl.setVisible(mt == MotionType.OBLIQUE_THROW)
        self.b_alpha_spin.setVisible(mt == MotionType.OBLIQUE_THROW)
        self._syncing = False
        _ = pa

    def _preset_pair(self, key: str) -> tuple[SimulationParams, SimulationParams]:
        base = self._base_params
        if key == "complementary":
            pa = SimulationParams(
                motion_type=MotionType.OBLIQUE_THROW,
                h0=0.0,
                v0=max(base.v0, 30.0),
                alpha_deg=60.0,
                g=base.g,
            )
            pb = SimulationParams(
                motion_type=MotionType.OBLIQUE_THROW,
                h0=0.0,
                v0=max(base.v0, 30.0),
                alpha_deg=30.0,
                g=base.g,
            )
            return pa, pb

        if key == "independence":
            h0 = base.h0 if base.h0 > 0 else 45.0
            pa = SimulationParams(
                motion_type=MotionType.HORIZONTAL_THROW,
                h0=h0,
                v0=max(base.v0, 20.0),
                g=base.g,
            )
            pb = SimulationParams(
                motion_type=MotionType.FREE_FALL,
                h0=h0,
                v0=0.0,
                g=base.g,
            )
            return pa, pb

        if key == "earth_moon":
            pa = SimulationParams(
                motion_type=base.motion_type,
                h0=base.h0,
                v0=base.v0,
                alpha_deg=base.alpha_deg,
                g=9.81,
                direction=base.direction,
            )
            pb = SimulationParams(
                motion_type=base.motion_type,
                h0=base.h0,
                v0=base.v0,
                alpha_deg=base.alpha_deg,
                g=1.62,
                direction=base.direction,
            )
            return pa, pb

        # Custom B based on same motion type as A
        h0_b = self.b_h0_spin.value()
        if base.motion_type in (MotionType.FREE_FALL, MotionType.HORIZONTAL_THROW) and h0_b <= 0:
            h0_b = max(base.h0, 10.0)
        if (
            base.motion_type == MotionType.VERTICAL_THROW
            and base.direction == VerticalDirection.DOWNWARD
            and h0_b <= 0
        ):
            h0_b = max(base.h0, 10.0)
        v0_b = 0.0 if base.motion_type == MotionType.FREE_FALL else max(self.b_v0_spin.value(), 1.0)
        pb = SimulationParams(
            motion_type=base.motion_type,
            h0=h0_b,
            v0=v0_b,
            alpha_deg=self.b_alpha_spin.value(),
            g=self.b_g_spin.value(),
            direction=base.direction,
        )
        return base, pb

    def build_pair(self) -> tuple[SimulationParams, SimulationParams]:
        key = self.preset_combo.currentData()
        return self._preset_pair(key)

    def _emit_current(self) -> None:
        pa, pb = self.build_pair()
        self.comparison_requested.emit(pa, pb)

    def retranslate(self) -> None:
        tr = self.tr
        self.title_lbl.setText(tr.t("comp_panel_title"))
        self.preset_lbl.setText(tr.t("comp_preset_label"))
        self.box_b.setTitle(tr.t("comp_body_b"))
        self.b_h0_lbl.setText(tr.t("param_h0"))
        self.b_v0_lbl.setText(tr.t("param_v0"))
        self.b_alpha_lbl.setText(tr.t("param_alpha"))
        self.b_g_lbl.setText(tr.t("param_g_value"))
        self.btn_apply.setText(tr.t("comp_apply"))

        labels = {
            "complementary": tr.t("comp_preset_complementary"),
            "independence": tr.t("comp_preset_independence"),
            "earth_moon": tr.t("comp_preset_earth_moon"),
            "custom": tr.t("comp_preset_custom"),
        }
        for i in range(self.preset_combo.count()):
            key = self.preset_combo.itemData(i)
            self.preset_combo.setItemText(i, labels[key])
