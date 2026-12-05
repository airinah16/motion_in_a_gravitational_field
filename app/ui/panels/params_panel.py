"""Side panel for Mode 2: Custom Initial Parameters (with t = 0 preview workflow)."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from app.i18n import Translator
from app.physics import (
    GRAVITY_PRESETS,
    MotionType,
    SimulationParams,
    VerticalDirection,
    VerticalThrowModel,
    get_model,
)


class _SpinSliderRow(QWidget):
    """Synchronized QDoubleSpinBox + QSlider pair."""

    value_changed = Signal(float)

    def __init__(
        self,
        minimum: float,
        maximum: float,
        step: float = 1.0,
        decimals: int = 1,
        scale: int = 10,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._scale = scale
        self._syncing = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        top = QHBoxLayout()
        self.label = QLabel()
        self.spin = QDoubleSpinBox()
        self.spin.setRange(minimum, maximum)
        self.spin.setSingleStep(step)
        self.spin.setDecimals(decimals)
        self.spin.setMinimumWidth(85)
        top.addWidget(self.label, 1)
        top.addWidget(self.spin)
        layout.addLayout(top)

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(int(round(minimum * scale)), int(round(maximum * scale)))
        layout.addWidget(self.slider)

        self.spin.valueChanged.connect(self._from_spin)
        self.slider.valueChanged.connect(self._from_slider)

    def _from_spin(self, val: float) -> None:
        if self._syncing:
            return
        self._syncing = True
        self.slider.setValue(int(round(val * self._scale)))
        self._syncing = False
        self.value_changed.emit(val)

    def _from_slider(self, iv: int) -> None:
        if self._syncing:
            return
        val = iv / self._scale
        self._syncing = True
        self.spin.setValue(val)
        self._syncing = False
        self.value_changed.emit(val)

    def set_value(self, val: float) -> None:
        self._syncing = True
        self.spin.setValue(val)
        self.slider.setValue(int(round(val * self._scale)))
        self._syncing = False

    def value(self) -> float:
        return float(self.spin.value())

    def set_range(self, minimum: float, maximum: float) -> None:
        self._syncing = True
        self.spin.setRange(minimum, maximum)
        self.slider.setRange(int(round(minimum * self._scale)), int(round(maximum * self._scale)))
        self._syncing = False


class ParamsPanel(QFrame):
    """Configures h0, v0, alpha, g; emits preview_changed on edit and run_requested on Run."""

    preview_changed = Signal(SimulationParams)
    run_requested = Signal(SimulationParams)
    reset_requested = Signal()

    def __init__(self, tr: Translator, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.tr = tr
        self._motion_type = MotionType.FREE_FALL
        self._direction = VerticalDirection.UPWARD
        self._mass = 1.0
        self._syncing = False
        self._build_ui()
        self.retranslate()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        self.title_lbl = QLabel()
        self.title_lbl.setObjectName("PanelTitle")
        layout.addWidget(self.title_lbl)

        self.hint_lbl = QLabel()
        self.hint_lbl.setObjectName("MutedHint")
        self.hint_lbl.setWordWrap(True)
        layout.addWidget(self.hint_lbl)

        self.row_h0 = _SpinSliderRow(0.0, 250.0, step=5.0, decimals=1, scale=2)
        self.row_v0 = _SpinSliderRow(1.0, 80.0, step=1.0, decimals=1, scale=2)
        self.row_alpha = _SpinSliderRow(5.0, 85.0, step=1.0, decimals=1, scale=2)

        for row in (self.row_h0, self.row_v0, self.row_alpha):
            row.value_changed.connect(self._on_param_edited)
            layout.addWidget(row)

        # Gravity preset + custom spinbox
        self.g_preset_lbl = QLabel()
        self.g_preset_combo = QComboBox()
        for key in ("textbook", "earth", "moon", "mars", "custom"):
            self.g_preset_combo.addItem("", key)
        self.g_preset_combo.currentIndexChanged.connect(self._on_g_preset_changed)

        g_val_row = QHBoxLayout()
        self.g_val_lbl = QLabel()
        self.g_spin = QDoubleSpinBox()
        self.g_spin.setRange(0.5, 30.0)
        self.g_spin.setSingleStep(0.1)
        self.g_spin.setDecimals(2)
        self.g_spin.setValue(10.0)
        self.g_spin.valueChanged.connect(self._on_g_spin_changed)
        g_val_row.addWidget(self.g_val_lbl, 1)
        g_val_row.addWidget(self.g_spin)

        layout.addWidget(self.g_preset_lbl)
        layout.addWidget(self.g_preset_combo)
        layout.addLayout(g_val_row)

        layout.addSpacing(8)

        self.btn_run = QPushButton()
        self.btn_run.setObjectName("SuccessButton")
        self.btn_run.setMinimumHeight(36)
        self.btn_run.clicked.connect(lambda: self.run_requested.emit(self.current_params()))
        layout.addWidget(self.btn_run)

        self.btn_reset = QPushButton()
        self.btn_reset.clicked.connect(self.reset_requested.emit)
        layout.addWidget(self.btn_reset)

        layout.addStretch()

    def load_params(self, params: SimulationParams) -> None:
        self._syncing = True
        self._motion_type = params.motion_type
        self._direction = params.direction
        self._mass = params.mass

        mt = params.motion_type
        if mt == MotionType.FREE_FALL:
            self.row_h0.set_range(5.0, 250.0)
            self.row_h0.setVisible(True)
            self.row_v0.setVisible(False)
            self.row_alpha.setVisible(False)
        elif mt == MotionType.VERTICAL_THROW:
            min_h = 5.0 if params.direction == VerticalDirection.DOWNWARD else 0.0
            self.row_h0.set_range(min_h, 200.0)
            self.row_h0.setVisible(True)
            self.row_v0.setVisible(True)
            self.row_alpha.setVisible(False)
        elif mt == MotionType.HORIZONTAL_THROW:
            self.row_h0.set_range(5.0, 200.0)
            self.row_h0.setVisible(True)
            self.row_v0.setVisible(True)
            self.row_alpha.setVisible(False)
        else:  # OBLIQUE_THROW
            self.row_h0.set_range(0.0, 150.0)
            self.row_h0.setVisible(True)
            self.row_v0.setVisible(True)
            self.row_alpha.setVisible(True)

        self.row_h0.set_value(params.h0)
        self.row_v0.set_value(max(params.v0, 1.0))
        self.row_alpha.set_value(params.alpha_deg)
        self.g_spin.setValue(params.g)
        self._sync_g_preset_from_value(params.g)
        self._syncing = False

    def _sync_g_preset_from_value(self, g_val: float) -> None:
        for i in range(self.g_preset_combo.count()):
            key = self.g_preset_combo.itemData(i)
            if key in GRAVITY_PRESETS and abs(GRAVITY_PRESETS[key] - g_val) < 1e-3:
                self.g_preset_combo.setCurrentIndex(i)
                return
        self.g_preset_combo.setCurrentIndex(self.g_preset_combo.count() - 1)

    def _on_g_preset_changed(self) -> None:
        if self._syncing:
            return
        key = self.g_preset_combo.currentData()
        if key in GRAVITY_PRESETS:
            self._syncing = True
            self.g_spin.setValue(GRAVITY_PRESETS[key])
            self._syncing = False
            self._on_param_edited()

    def _on_g_spin_changed(self, val: float) -> None:
        if self._syncing:
            return
        self._syncing = True
        self._sync_g_preset_from_value(val)
        self._syncing = False
        self._on_param_edited()

    def _on_param_edited(self) -> None:
        if self._syncing:
            return
        self.preview_changed.emit(self.current_params())

    def current_params(self) -> SimulationParams:
        v0 = 0.0 if self._motion_type == MotionType.FREE_FALL else self.row_v0.value()
        h0 = self.row_h0.value()
        if (
            self._motion_type == MotionType.VERTICAL_THROW
            and self._direction == VerticalDirection.DOWNWARD
            and h0 <= 0
        ):
            h0 = VerticalThrowModel().default_downward_params().h0
        params = SimulationParams(
            motion_type=self._motion_type,
            h0=h0,
            v0=v0,
            alpha_deg=self.row_alpha.value(),
            g=float(self.g_spin.value()),
            direction=self._direction,
            mass=self._mass,
        )
        # Ensure physical validity
        get_model(self._motion_type).validate(params)
        return params

    def retranslate(self) -> None:
        tr = self.tr
        self.title_lbl.setText(tr.t("params_panel_title"))
        self.hint_lbl.setText(tr.t("params_preview_hint"))
        self.row_h0.label.setText(tr.t("param_h0"))
        self.row_v0.label.setText(tr.t("param_v0"))
        self.row_alpha.label.setText(tr.t("param_alpha"))
        self.g_preset_lbl.setText(tr.t("param_g_preset"))
        self.g_val_lbl.setText(tr.t("param_g_value"))
        self.btn_run.setText(tr.t("btn_run_animation"))
        self.btn_reset.setText(tr.t("btn_reset_theoretical"))

        preset_labels = {
            "textbook": tr.t("g_textbook"),
            "earth": tr.t("g_earth"),
            "moon": tr.t("g_moon"),
            "mars": tr.t("g_mars"),
            "custom": tr.t("g_custom"),
        }
        for i in range(self.g_preset_combo.count()):
            key = self.g_preset_combo.itemData(i)
            self.g_preset_combo.setItemText(i, preset_labels[key])
