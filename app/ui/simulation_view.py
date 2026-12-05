"""Simulation Workspace screen (Screen 2 of QStackedWidget)."""

from __future__ import annotations

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.i18n import Translator
from app.physics import (
    MotionType,
    SimulationParams,
    StudyMode,
    VerticalDirection,
    VerticalThrowModel,
    get_model,
)
from app.rendering import RenderConfig, SceneRenderer
from app.ui.export_dialog import ExportDialog
from app.ui.panels import (
    ComparisonPanel,
    GraphsPanel,
    ParamsPanel,
    StrobePanel,
    TargetPanel,
)
from app.ui.playback_bar import PlaybackBar


class SimulationView(QWidget):
    """Hosts top toolbar, Matplotlib QtAgg canvas, Options side panel, and PlaybackBar."""

    back_requested = Signal()
    language_changed = Signal(str)

    TICK_MS = 33
    BASE_TIME_SCALE = 0.55  # gentle classroom slow-motion at 1.0x speed
    PEAK_HOLD_MS = 900
    IMPACT_HOLD_MS = 1150

    def __init__(self, tr: Translator, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.tr = tr
        self.renderer = SceneRenderer()
        self.fig = Figure(figsize=(11.5, 6.2), dpi=100)
        self.canvas = FigureCanvasQTAgg(self.fig)

        self._motion_type = MotionType.FREE_FALL
        self._params = get_model(MotionType.FREE_FALL).default_params()
        self._mode = StudyMode.THEORETICAL
        self._config = RenderConfig(params=self._params)

        self._t: float = 0.0
        self._paused: bool = False
        self._speed: float = 1.0
        self._hold_remaining_ms: int = 0
        self._hold_kind: str = ""
        self._syncing_controls: bool = False

        self._timer = QTimer(self)
        self._timer.setInterval(self.TICK_MS)
        self._timer.timeout.connect(self._on_timer_tick)

        self._build_ui()
        self.retranslate()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # --- Top Bar ---
        top_bar = QFrame()
        top_bar.setObjectName("TopBar")
        top_lay = QHBoxLayout(top_bar)
        top_lay.setContentsMargins(14, 10, 14, 10)
        top_lay.setSpacing(10)

        self.btn_back = QPushButton()
        self.btn_back.clicked.connect(self._on_back)
        top_lay.addWidget(self.btn_back)

        self.motion_title_lbl = QLabel()
        self.motion_title_lbl.setStyleSheet("font-size: 15px; font-weight: 700; color: #1B365D;")
        top_lay.addWidget(self.motion_title_lbl)

        # Case 2 Vertical direction sub-option
        self.dir_container = QWidget()
        dir_lay = QHBoxLayout(self.dir_container)
        dir_lay.setContentsMargins(6, 0, 6, 0)
        dir_lay.setSpacing(4)
        self.dir_lbl = QLabel()
        self.dir_combo = QComboBox()
        self.dir_combo.addItem("", VerticalDirection.UPWARD)
        self.dir_combo.addItem("", VerticalDirection.DOWNWARD)
        self.dir_combo.currentIndexChanged.connect(self._on_direction_changed)
        dir_lay.addWidget(self.dir_lbl)
        dir_lay.addWidget(self.dir_combo)
        top_lay.addWidget(self.dir_container)

        top_lay.addStretch()

        # Options / Study Mode dropdown
        self.mode_lbl = QLabel()
        self.mode_combo = QComboBox()
        self.mode_combo.setMinimumWidth(220)
        for mode in StudyMode:
            self.mode_combo.addItem("", mode)
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        top_lay.addWidget(self.mode_lbl)
        top_lay.addWidget(self.mode_combo)

        self.btn_export = QPushButton()
        self.btn_export.setObjectName("PrimaryButton")
        self.btn_export.clicked.connect(self._open_export_dialog)
        top_lay.addWidget(self.btn_export)

        self.btn_ro = QPushButton("RO")
        self.btn_en = QPushButton("EN")
        self.btn_ro.clicked.connect(lambda: self.language_changed.emit("ro"))
        self.btn_en.clicked.connect(lambda: self.language_changed.emit("en"))
        top_lay.addWidget(self.btn_ro)
        top_lay.addWidget(self.btn_en)

        root.addWidget(top_bar)

        # --- Center Workspace: Matplotlib Canvas + Collapsible Study Mode Side Panel ---
        center = QHBoxLayout()
        center.setContentsMargins(0, 0, 0, 0)
        center.setSpacing(0)

        center.addWidget(self.canvas, 1)

        self.side_frame = QFrame()
        self.side_frame.setObjectName("SidePanel")
        self.side_frame.setFixedWidth(300)
        side_outer = QVBoxLayout(self.side_frame)
        side_outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        self.panel_stack = QStackedWidget()
        self.params_panel = ParamsPanel(self.tr)
        self.comparison_panel = ComparisonPanel(self.tr)
        self.graphs_panel = GraphsPanel(self.tr)
        self.strobe_panel = StrobePanel(self.tr)
        self.target_panel = TargetPanel(self.tr)

        self.panel_stack.addWidget(self.params_panel)       # index 0
        self.panel_stack.addWidget(self.comparison_panel)   # index 1
        self.panel_stack.addWidget(self.graphs_panel)       # index 2
        self.panel_stack.addWidget(self.strobe_panel)       # index 3
        self.panel_stack.addWidget(self.target_panel)       # index 4

        scroll.setWidget(self.panel_stack)
        side_outer.addWidget(scroll)
        center.addWidget(self.side_frame)
        root.addLayout(center, 1)

        # --- Bottom Playback Bar ---
        self.playback_bar = PlaybackBar(self.tr)
        root.addWidget(self.playback_bar)

        # Connect signals
        self.playback_bar.step_back_clicked.connect(self.step_back)
        self.playback_bar.play_pause_clicked.connect(self.toggle_pause)
        self.playback_bar.step_forward_clicked.connect(self.step_forward)
        self.playback_bar.restart_clicked.connect(self.restart_animation)
        self.playback_bar.time_scrubbed.connect(self.scrub_to_time)
        self.playback_bar.speed_changed.connect(self._on_speed_changed)

        self.params_panel.preview_changed.connect(self._on_custom_preview)
        self.params_panel.run_requested.connect(self._on_custom_run)
        self.params_panel.reset_requested.connect(self._on_reset_theoretical)
        self.comparison_panel.comparison_requested.connect(self._on_comparison_run)
        self.graphs_panel.settings_changed.connect(self._on_graphs_changed)
        self.strobe_panel.settings_changed.connect(self._on_strobe_changed)
        self.target_panel.verify_requested.connect(self._on_target_verify)

    def load_motion(self, motion_type: MotionType) -> None:
        """Open a motion cleanly in Theoretical / Standard mode and start playing."""
        self._syncing_controls = True
        self._motion_type = motion_type
        self._params = get_model(motion_type).default_params()
        self._mode = StudyMode.THEORETICAL

        self.dir_container.setVisible(motion_type == MotionType.VERTICAL_THROW)
        self.dir_combo.setCurrentIndex(0)
        self.mode_combo.setCurrentIndex(0)  # StudyMode.THEORETICAL
        self.side_frame.setVisible(False)
        self.params_panel.load_params(self._params)
        self.target_panel.configure_for_motion(motion_type)
        self._syncing_controls = False

        self.retranslate()
        self._apply_config(RenderConfig(params=self._params), auto_play=True)

    def stop_playback(self) -> None:
        self._timer.stop()

    def _on_back(self) -> None:
        self.stop_playback()
        self.back_requested.emit()

    def _on_direction_changed(self) -> None:
        if self._syncing_controls or self._motion_type != MotionType.VERTICAL_THROW:
            return
        direction = self.dir_combo.currentData()
        vmodel = VerticalThrowModel()
        if direction == VerticalDirection.DOWNWARD:
            new_h0 = self._params.h0 if self._params.h0 > 0 else vmodel.default_downward_params().h0
            self._params = SimulationParams(
                motion_type=MotionType.VERTICAL_THROW,
                h0=new_h0,
                v0=self._params.v0 if self._params.v0 > 0 else 15.0,
                g=self._params.g,
                direction=VerticalDirection.DOWNWARD,
                mass=self._params.mass,
            )
        else:
            self._params = vmodel.default_params()
        self.params_panel.load_params(self._params)
        self._rebuild_for_current_mode(auto_play=True)

    def _on_mode_changed(self) -> None:
        if self._syncing_controls:
            return
        self._mode = self.mode_combo.currentData()
        self._rebuild_for_current_mode(auto_play=True)

    def _rebuild_for_current_mode(self, auto_play: bool = True) -> None:
        mode = self._mode
        if mode == StudyMode.THEORETICAL:
            self.side_frame.setVisible(False)
            self._params = (
                VerticalThrowModel().default_downward_params()
                if (
                    self._motion_type == MotionType.VERTICAL_THROW
                    and self.dir_combo.currentData() == VerticalDirection.DOWNWARD
                )
                else get_model(self._motion_type).default_params()
            )
            self._apply_config(RenderConfig(params=self._params), auto_play=auto_play)
            return

        self.side_frame.setVisible(True)

        if mode == StudyMode.CUSTOM_PARAMS:
            self.panel_stack.setCurrentWidget(self.params_panel)
            self.params_panel.load_params(self._params)
            # Show clean t=0 preview waiting for "Run Animation"
            self._apply_config(
                RenderConfig(params=self._params, preview_only=True), auto_play=False
            )
        elif mode == StudyMode.COMPARISON:
            self.panel_stack.setCurrentWidget(self.comparison_panel)
            pa, pb = self.comparison_panel.configure_for_motion(self._params)
            self._apply_config(
                RenderConfig(params=pa, comparison_params=pb), auto_play=True
            )
        elif mode == StudyMode.GRAPHS:
            self.panel_stack.setCurrentWidget(self.graphs_panel)
            show_k, show_e, mass = self.graphs_panel.current_settings()
            p_mass = SimulationParams(
                motion_type=self._params.motion_type,
                h0=self._params.h0,
                v0=self._params.v0,
                alpha_deg=self._params.alpha_deg,
                g=self._params.g,
                direction=self._params.direction,
                mass=mass,
            )
            self._params = p_mass
            self._apply_config(
                RenderConfig(
                    params=p_mass,
                    show_graphs=True,
                    show_kinematics=show_k,
                    show_energy=show_e,
                ),
                auto_play=True,
            )
        elif mode == StudyMode.STROBOSCOPE:
            self.panel_stack.setCurrentWidget(self.strobe_panel)
            dt_s, show_proj = self.strobe_panel.current_settings()
            self._apply_config(
                RenderConfig(
                    params=self._params,
                    strobe_enabled=True,
                    strobe_dt=dt_s,
                    strobe_projections=show_proj,
                ),
                auto_play=True,
            )
        elif mode == StudyMode.TARGET_QUIZ:
            self.panel_stack.setCurrentWidget(self.target_panel)
            self.target_panel.configure_for_motion(self._motion_type)
            self._apply_config(
                RenderConfig(
                    params=self._params,
                    preview_only=True,
                    target_metric=self.target_panel.current_metric(),
                    target_guess=None,
                    target_revealed=False,
                ),
                auto_play=False,
            )

    def _apply_config(self, config: RenderConfig, auto_play: bool) -> None:
        try:
            self.renderer.configure(self.fig, config, self.tr)
        except ValueError as exc:
            QMessageBox.warning(self, self.tr.t("validation_error_title"), str(exc))
            return

        self._config = config
        self._t = 0.0
        self._hold_remaining_ms = 0
        self._hold_kind = ""
        self.playback_bar.set_duration(self.renderer.total_duration())
        self.playback_bar.set_time(0.0)
        self._set_paused(not auto_play)
        self.renderer.draw_at_time(0.0, paused=self._paused)
        self.canvas.draw_idle()

    # --- Side Panel Handlers ---
    def _on_custom_preview(self, params: SimulationParams) -> None:
        self._params = params
        self._apply_config(RenderConfig(params=params, preview_only=True), auto_play=False)

    def _on_custom_run(self, params: SimulationParams) -> None:
        self._params = params
        self._apply_config(RenderConfig(params=params, preview_only=False), auto_play=True)

    def _on_reset_theoretical(self) -> None:
        self._params = get_model(self._motion_type).default_params()
        self.params_panel.load_params(self._params)
        self._apply_config(RenderConfig(params=self._params, preview_only=False), auto_play=True)

    def _on_comparison_run(self, pa: SimulationParams, pb: SimulationParams) -> None:
        self._apply_config(RenderConfig(params=pa, comparison_params=pb), auto_play=True)

    def _on_graphs_changed(self, show_k: bool, show_e: bool, mass: float) -> None:
        p = SimulationParams(
            motion_type=self._params.motion_type,
            h0=self._params.h0,
            v0=self._params.v0,
            alpha_deg=self._params.alpha_deg,
            g=self._params.g,
            direction=self._params.direction,
            mass=mass,
        )
        self._params = p
        self._apply_config(
            RenderConfig(
                params=p, show_graphs=True, show_kinematics=show_k, show_energy=show_e
            ),
            auto_play=not self._paused,
        )

    def _on_strobe_changed(self, dt_s: float, show_proj: bool) -> None:
        self._apply_config(
            RenderConfig(
                params=self._params,
                strobe_enabled=True,
                strobe_dt=dt_s,
                strobe_projections=show_proj,
            ),
            auto_play=not self._paused,
        )

    def _on_target_verify(self, metric: str, guess: float) -> None:
        self._apply_config(
            RenderConfig(
                params=self._params,
                preview_only=False,
                target_metric=metric,
                target_guess=guess,
                target_revealed=False,
            ),
            auto_play=True,
        )

    # --- Playback & Step-by-Step Engine ---
    def _set_paused(self, paused: bool) -> None:
        self._paused = paused
        self.playback_bar.set_paused(paused)
        if paused:
            self._timer.stop()
        else:
            if not self._timer.isActive():
                self._timer.start()

    def toggle_pause(self) -> None:
        if self._config.preview_only:
            # Pressing Play/Space from preview immediately starts the animation
            self._apply_config(
                RenderConfig(
                    params=self._config.params,
                    comparison_params=self._config.comparison_params,
                    preview_only=False,
                    show_graphs=self._config.show_graphs,
                    show_kinematics=self._config.show_kinematics,
                    show_energy=self._config.show_energy,
                    strobe_enabled=self._config.strobe_enabled,
                    strobe_dt=self._config.strobe_dt,
                    strobe_projections=self._config.strobe_projections,
                    target_metric=self._config.target_metric,
                    target_guess=self._config.target_guess,
                    target_revealed=self._config.target_revealed,
                ),
                auto_play=True,
            )
            return

        if self._t >= self.renderer.total_duration() - 1e-6 and self._paused:
            self._t = 0.0
            self._hold_remaining_ms = 0
        self._set_paused(not self._paused)
        self.renderer.draw_at_time(self._t, paused=self._paused)
        self.canvas.draw_idle()

    def restart_animation(self) -> None:
        self._t = 0.0
        self._hold_remaining_ms = 0
        self._hold_kind = ""
        if self._config.preview_only:
            self._apply_config(
                RenderConfig(params=self._config.params, preview_only=False),
                auto_play=True,
            )
            return
        self.playback_bar.set_time(0.0)
        self.renderer.draw_at_time(0.0, paused=self._paused)
        self.canvas.draw_idle()

    def step_forward(self) -> None:
        self._exit_preview_if_needed()
        self._hold_remaining_ms = 0
        self._set_paused(True)
        model = get_model(self._config.params.motion_type)
        t_total = self.renderer.total_duration()
        if self._config.comparison_params is None:
            self._t = model.next_step_time(self._config.params, self._t)
        else:
            dt = model.recommended_step_dt(self._config.params)
            self._t = min(self._t + dt, t_total)
        self._sync_frame_after_manual_move()

    def step_back(self) -> None:
        self._exit_preview_if_needed()
        self._hold_remaining_ms = 0
        self._set_paused(True)
        model = get_model(self._config.params.motion_type)
        if self._config.comparison_params is None:
            self._t = model.prev_step_time(self._config.params, self._t)
        else:
            dt = model.recommended_step_dt(self._config.params)
            self._t = max(self._t - dt, 0.0)
        self._sync_frame_after_manual_move()

    def scrub_to_time(self, t: float) -> None:
        self._exit_preview_if_needed()
        self._hold_remaining_ms = 0
        self._set_paused(True)
        self._t = max(0.0, min(t, self.renderer.total_duration()))
        self._sync_frame_after_manual_move()

    def _exit_preview_if_needed(self) -> None:
        if self._config.preview_only:
            cfg = RenderConfig(
                params=self._config.params,
                comparison_params=self._config.comparison_params,
                preview_only=False,
                show_graphs=self._config.show_graphs,
                show_kinematics=self._config.show_kinematics,
                show_energy=self._config.show_energy,
                strobe_enabled=self._config.strobe_enabled,
                strobe_dt=self._config.strobe_dt,
                strobe_projections=self._config.strobe_projections,
                target_metric=self._config.target_metric,
                target_guess=self._config.target_guess,
                target_revealed=self._config.target_revealed,
            )
            self._config = cfg
            self.renderer.configure(self.fig, cfg, self.tr)

    def _sync_frame_after_manual_move(self) -> None:
        self.playback_bar.set_time(self._t)
        self.renderer.draw_at_time(self._t, paused=True)
        self._maybe_reveal_target()
        self.canvas.draw_idle()

    def _on_speed_changed(self, mult: float) -> None:
        self._speed = mult

    def _on_timer_tick(self) -> None:
        if self._paused:
            return

        t_total = self.renderer.total_duration()
        summary_a = self.renderer.summary_a
        t_peak = summary_a.t_peak if summary_a is not None else None

        # Respect active pedagogical pause at PEAK or IMPACT
        if self._hold_remaining_ms > 0:
            self._hold_remaining_ms -= self.TICK_MS
            if self._hold_remaining_ms <= 0:
                self._hold_remaining_ms = 0
                if self._hold_kind == "impact":
                    self._t = 0.0
                    self._hold_kind = ""
                    self.playback_bar.set_time(0.0)
                    self.renderer.draw_at_time(0.0, paused=False)
                    self.canvas.draw_idle()
                else:
                    self._hold_kind = ""
            return

        dt_phys = (self.TICK_MS / 1000.0) * self._speed * self.BASE_TIME_SCALE
        next_t = self._t + dt_phys
        eps = 1e-6

        # Snap & hold briefly at PEAK (h_max, v_y = 0)
        if t_peak is not None and self._t + eps < t_peak <= next_t + eps:
            self._t = t_peak
            self._hold_remaining_ms = self.PEAK_HOLD_MS
            self._hold_kind = "peak"
        elif next_t >= t_total - eps:
            self._t = t_total
            if self._maybe_reveal_target():
                self._set_paused(True)
            else:
                self._hold_remaining_ms = self.IMPACT_HOLD_MS
                self._hold_kind = "impact"
        else:
            self._t = next_t

        self.playback_bar.set_time(self._t)
        self.renderer.draw_at_time(self._t, paused=self._paused)
        self.canvas.draw_idle()

    def _maybe_reveal_target(self) -> bool:
        """If in Target Quiz mode and projectile reached impact, reveal answer & evaluate."""
        if (
            self._mode == StudyMode.TARGET_QUIZ
            and self._config.target_metric is not None
            and self._config.target_guess is not None
            and not self._config.target_revealed
            and self._t >= self.renderer.total_duration() - 1e-5
            and self.renderer.summary_a is not None
        ):
            revealed_cfg = RenderConfig(
                params=self._config.params,
                preview_only=False,
                target_metric=self._config.target_metric,
                target_guess=self._config.target_guess,
                target_revealed=True,
            )
            self._config = revealed_cfg
            self.renderer.configure(self.fig, revealed_cfg, self.tr)
            self.renderer.draw_at_time(self._t, paused=True)
            self.target_panel.show_evaluation(
                self._config.target_metric,
                self._config.target_guess,
                self.renderer.summary_a,
            )
            return True
        return False

    def _open_export_dialog(self) -> None:
        was_running = not self._paused
        self._set_paused(True)
        dlg = ExportDialog(self._config, self.tr, current_t=self._t, parent=self)
        dlg.exec()
        if was_running:
            self._set_paused(False)

    def retranslate(self) -> None:
        tr = self.tr
        self._syncing_controls = True
        self.btn_back.setText(tr.t("back_to_menu"))
        self.dir_lbl.setText(tr.t("direction_label"))
        self.dir_combo.setItemText(0, tr.t("direction_upward"))
        self.dir_combo.setItemText(1, tr.t("direction_downward"))
        self.mode_lbl.setText(tr.t("options_label"))
        self.btn_export.setText(tr.t("btn_export"))

        mode_keys = {
            StudyMode.THEORETICAL: "mode_theoretical",
            StudyMode.CUSTOM_PARAMS: "mode_custom_params",
            StudyMode.COMPARISON: "mode_comparison",
            StudyMode.GRAPHS: "mode_graphs",
            StudyMode.STROBOSCOPE: "mode_stroboscope",
            StudyMode.TARGET_QUIZ: "mode_target_quiz",
        }
        for i in range(self.mode_combo.count()):
            m = self.mode_combo.itemData(i)
            self.mode_combo.setItemText(i, tr.t(mode_keys[m]))

        title_keys = {
            MotionType.FREE_FALL: "motion_free_fall_title",
            MotionType.VERTICAL_THROW: "motion_vertical_throw_title",
            MotionType.HORIZONTAL_THROW: "motion_horizontal_throw_title",
            MotionType.OBLIQUE_THROW: "motion_oblique_throw_title",
        }
        self.motion_title_lbl.setText(tr.t(title_keys[self._motion_type]))

        is_ro = tr.lang == "ro"
        self.btn_ro.setObjectName("LangButtonActive" if is_ro else "LangButtonInactive")
        self.btn_en.setObjectName("LangButtonInactive" if is_ro else "LangButtonActive")
        for btn in (self.btn_ro, self.btn_en):
            btn.style().unpolish(btn)
            btn.style().polish(btn)

        self.playback_bar.retranslate()
        self.params_panel.retranslate()
        self.comparison_panel.retranslate()
        self.graphs_panel.retranslate()
        self.strobe_panel.retranslate()
        self.target_panel.retranslate()
        self._syncing_controls = False

        # Re-render Matplotlib figure with updated language strings
        if self.renderer.config is not None:
            self.renderer.configure(self.fig, self._config, self.tr)
            self.renderer.draw_at_time(self._t, paused=self._paused)
            self.canvas.draw_idle()
