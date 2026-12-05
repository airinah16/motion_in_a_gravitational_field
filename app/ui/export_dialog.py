"""Modal Export Dialog for clean off-screen GIF and high-DPI PNG generation."""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import QStandardPaths, QThread, Signal
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QDialog,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from app.export import ExportCancelledError, export_gif, export_png
from app.i18n import Translator
from app.physics import get_model
from app.rendering import RenderConfig


def default_export_directory() -> Path:
    """Return a safe, user-writable directory across Windows, macOS (.app), and Linux."""
    candidates = [
        QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation),
        QStandardPaths.writableLocation(QStandardPaths.StandardLocation.PicturesLocation),
        QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation),
    ]
    for loc in candidates:
        if loc:
            p = Path(loc)
            if p.is_dir() and os.access(p, os.W_OK):
                return p
    home = Path.home()
    if home.is_dir() and os.access(home, os.W_OK):
        return home
    return Path.cwd()


class _ExportWorker(QThread):
    progress = Signal(int, int)
    finished_ok = Signal(str)
    failed = Signal(str)

    def __init__(
        self,
        is_gif: bool,
        config: RenderConfig,
        tr: Translator,
        output_path: str,
        target_width: int,
        current_t: float | None = None,
    ) -> None:
        super().__init__()
        self.is_gif = is_gif
        self.config = config
        self.tr = Translator(tr.lang)
        self.output_path = output_path
        self.target_width = target_width
        self.current_t = current_t
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    def run(self) -> None:
        try:
            if self.is_gif:
                dest = export_gif(
                    self.config,
                    self.tr,
                    self.output_path,
                    target_width=self.target_width,
                    progress_callback=lambda done, total: self.progress.emit(done, total),
                    cancel_check=lambda: self._cancelled,
                )
            else:
                dest = export_png(
                    self.config,
                    self.tr,
                    self.output_path,
                    t=self.current_t,
                    target_width=self.target_width,
                )
            self.finished_ok.emit(str(dest))
        except ExportCancelledError:
            self.failed.emit("__CANCELLED__")
        except Exception as exc:  # pragma: no cover - defensive UI reporting
            self.failed.emit(str(exc))


class ExportDialog(QDialog):
    """Configures format (GIF/PNG), source (Current vs Theoretical), layout, and screen-matched resolution."""

    def __init__(
        self,
        current_config: RenderConfig,
        tr: Translator,
        current_t: float | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.current_config = current_config
        self.tr = tr
        self.current_t = current_t
        self._worker: _ExportWorker | None = None
        self._screen_w, self._screen_h = self._detect_screen_resolution()
        self.setWindowTitle(tr.t("export_dialog_title"))
        self.setMinimumWidth(460)
        self._build_ui()

    def _detect_screen_resolution(self) -> tuple[int, int]:
        screen = self.screen() or QApplication.primaryScreen()
        if screen is not None:
            geo = screen.geometry()
            dpr = max(1.0, float(screen.devicePixelRatio()))
            w = int(round(geo.width() * dpr))
            h = int(round(geo.height() * dpr))
            if w >= 1280 and h >= 720:
                return w, h
        return 1920, 1080

    def _build_ui(self) -> None:
        tr = self.tr
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # Format group
        fmt_box = QGroupBox(tr.t("export_format_group"))
        fmt_lay = QVBoxLayout(fmt_box)
        self.rb_gif = QRadioButton(tr.t("export_format_gif"))
        self.rb_png = QRadioButton(tr.t("export_format_png"))
        self.rb_gif.setChecked(True)
        fmt_grp = QButtonGroup(self)
        fmt_grp.addButton(self.rb_gif)
        fmt_grp.addButton(self.rb_png)
        fmt_lay.addWidget(self.rb_gif)
        fmt_lay.addWidget(self.rb_png)
        layout.addWidget(fmt_box)

        # Parameter source group (Current vs Theoretical baseline)
        src_box = QGroupBox(tr.t("export_source_group"))
        src_lay = QVBoxLayout(src_box)
        self.rb_current = QRadioButton(tr.t("export_source_current"))
        self.rb_theoretical = QRadioButton(tr.t("export_source_theoretical"))
        self.rb_current.setChecked(True)
        src_grp = QButtonGroup(self)
        src_grp.addButton(self.rb_current)
        src_grp.addButton(self.rb_theoretical)
        src_lay.addWidget(self.rb_current)
        src_lay.addWidget(self.rb_theoretical)
        layout.addWidget(src_box)

        # Visual content group (Complete vs Plot Only)
        lay_box = QGroupBox(tr.t("export_layout_group"))
        lay_lay = QVBoxLayout(lay_box)
        self.rb_complete = QRadioButton(tr.t("export_layout_complete"))
        self.rb_plot_only = QRadioButton(tr.t("export_layout_plot_only"))
        self.rb_complete.setChecked(True)
        lay_grp = QButtonGroup(self)
        lay_grp.addButton(self.rb_complete)
        lay_grp.addButton(self.rb_plot_only)
        lay_lay.addWidget(self.rb_complete)
        lay_lay.addWidget(self.rb_plot_only)
        layout.addWidget(lay_box)

        # Resolution group (Auto Screen Resolution default)
        res_box = QGroupBox(tr.t("export_resolution_group"))
        res_lay = QVBoxLayout(res_box)
        self.res_combo = QComboBox()
        self.res_combo.addItem(
            tr.t("export_res_auto", w=self._screen_w, h=self._screen_h),
            self._screen_w,
        )
        self.res_combo.addItem(tr.t("export_res_fhd"), 1920)
        self.res_combo.addItem(tr.t("export_res_qhd"), 2560)
        self.res_combo.addItem(tr.t("export_res_uhd"), 3840)
        res_lay.addWidget(self.res_combo)
        layout.addWidget(res_box)

        # Buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.btn_cancel = QPushButton(tr.t("export_btn_cancel"))
        self.btn_save = QPushButton(tr.t("export_btn_save"))
        self.btn_save.setObjectName("PrimaryButton")
        self.btn_cancel.clicked.connect(self.reject)
        self.btn_save.clicked.connect(self._start_export)
        btn_row.addWidget(self.btn_cancel)
        btn_row.addWidget(self.btn_save)
        layout.addLayout(btn_row)

    def _stop_worker_safely(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            self._worker.cancel()
            self._worker.wait(5000)

    def reject(self) -> None:
        self._stop_worker_safely()
        super().reject()

    def closeEvent(self, event: QCloseEvent) -> None:
        self._stop_worker_safely()
        super().closeEvent(event)

    def _build_export_config(self) -> RenderConfig:
        plot_only = self.rb_plot_only.isChecked()
        if self.rb_theoretical.isChecked():
            model = get_model(self.current_config.params.motion_type)
            return RenderConfig(
                params=model.default_params(),
                preview_only=False,
                plot_only=plot_only,
            )
        return RenderConfig(
            params=self.current_config.params,
            comparison_params=self.current_config.comparison_params,
            preview_only=False,
            plot_only=plot_only,
            show_graphs=self.current_config.show_graphs and not plot_only,
            show_kinematics=self.current_config.show_kinematics,
            show_energy=self.current_config.show_energy,
            strobe_enabled=self.current_config.strobe_enabled,
            strobe_dt=self.current_config.strobe_dt,
            strobe_projections=self.current_config.strobe_projections,
        )

    def _default_filename(self, is_gif: bool, cfg: RenderConfig) -> str:
        ext = "gif" if is_gif else "png"
        suffix = "_theoretical" if self.rb_theoretical.isChecked() else ""
        if cfg.plot_only:
            suffix += "_plot_only"
        return f"{cfg.params.motion_type.value}{suffix}.{ext}"

    def _start_export(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            return

        is_gif = self.rb_gif.isChecked()
        cfg = self._build_export_config()
        target_width = int(self.res_combo.currentData())
        default_name = str(default_export_directory() / self._default_filename(is_gif, cfg))
        file_filter = "GIF Animation (*.gif)" if is_gif else "PNG Image (*.png)"
        selected_path, _ = QFileDialog.getSaveFileName(
            self, self.tr.t("export_dialog_title"), default_name, file_filter
        )
        if not selected_path:
            return

        expected_ext = ".gif" if is_gif else ".png"
        if not selected_path.lower().endswith(expected_ext):
            selected_path += expected_ext

        self.btn_save.setEnabled(False)

        progress = QProgressDialog(
            self.tr.t("export_progress_gif" if is_gif else "export_progress_png"),
            self.tr.t("export_btn_cancel"),
            0,
            100 if is_gif else 0,
            self,
        )
        progress.setWindowTitle(self.tr.t("export_progress_title"))
        progress.setMinimumDuration(0)
        progress.setAutoClose(False)
        progress.setAutoReset(False)
        progress.show()

        snap_t = None if self.rb_theoretical.isChecked() else self.current_t
        worker = _ExportWorker(
            is_gif, cfg, self.tr, selected_path, target_width=target_width, current_t=snap_t
        )
        self._worker = worker

        def on_progress(done: int, total: int) -> None:
            progress.setMaximum(total)
            progress.setValue(done)

        def on_ok(path: str) -> None:
            progress.close()
            self.btn_save.setEnabled(True)
            QMessageBox.information(
                self,
                self.tr.t("export_success_title"),
                self.tr.t("export_success_msg", path=path),
            )
            self.accept()

        def on_fail(err: str) -> None:
            progress.close()
            self.btn_save.setEnabled(True)
            if err != "__CANCELLED__":
                QMessageBox.critical(self, self.tr.t("export_error_title"), err)

        progress.canceled.connect(worker.cancel)
        worker.progress.connect(on_progress)
        worker.finished_ok.connect(on_ok)
        worker.failed.connect(on_fail)
        worker.start()
