"""Home / Motion Selection screen (Screen 1 of QStackedWidget)."""

from __future__ import annotations

from PySide6.QtCore import QRect, Qt, Signal
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.i18n import Translator
from app.physics import MotionType
from app.rendering import render_formula_card_png, render_motion_sketch_png


class _ScaledPixmapWidget(QWidget):
    """Paints a high-DPI QPixmap crisply scaled to fill available space while preserving aspect ratio."""

    def __init__(self, png_bytes: bytes, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._pixmap = QPixmap()
        self._pixmap.loadFromData(png_bytes, "PNG")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, _event) -> None:  # type: ignore[override]
        if self._pixmap.isNull() or self.width() <= 2 or self.height() <= 2:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        target_size = self._pixmap.size().scaled(
            self.size(), Qt.AspectRatioMode.KeepAspectRatio
        )
        x = (self.width() - target_size.width()) // 2
        y = (self.height() - target_size.height()) // 2
        painter.drawPixmap(QRect(x, y, target_size.width(), target_size.height()), self._pixmap)


class _MotionCard(QFrame):
    clicked = Signal(MotionType)

    def __init__(
        self,
        motion_type: MotionType,
        accent_color: str,
        case_badge: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.motion_type = motion_type
        self.setObjectName("MotionCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(10)

        # Header row: Case badge + Title
        header_row = QHBoxLayout()
        header_row.setSpacing(10)
        badge = QLabel(case_badge)
        badge.setStyleSheet(
            f"background-color: {accent_color}; color: white; font-weight: 700; "
            f"border-radius: 6px; padding: 3px 9px; font-size: 12px;"
        )
        self.title_lbl = QLabel()
        self.title_lbl.setObjectName("CardTitle")
        self.title_lbl.setWordWrap(True)
        header_row.addWidget(badge)
        header_row.addWidget(self.title_lbl, 1)
        layout.addLayout(header_row)

        # Main visual content row: Left (description + large TeX formulas) | Right (suggestive sketch)
        body_row = QHBoxLayout()
        body_row.setSpacing(12)

        left_col = QVBoxLayout()
        left_col.setSpacing(8)

        self.desc_lbl = QLabel()
        self.desc_lbl.setObjectName("CardDesc")
        self.desc_lbl.setWordWrap(True)
        left_col.addWidget(self.desc_lbl)

        self.formula_view = _ScaledPixmapWidget(render_formula_card_png(motion_type, dpi=200))
        self.formula_view.setMinimumHeight(96)
        left_col.addWidget(self.formula_view, 1)

        body_row.addLayout(left_col, 11)

        self.sketch_view = _ScaledPixmapWidget(render_motion_sketch_png(motion_type, dpi=200))
        self.sketch_view.setMinimumSize(185, 130)
        body_row.addWidget(self.sketch_view, 10)

        layout.addLayout(body_row, 1)

        # Footer action row
        self.open_btn = QPushButton()
        self.open_btn.setObjectName("PrimaryButton")
        self.open_btn.clicked.connect(lambda: self.clicked.emit(self.motion_type))
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_row.addWidget(self.open_btn)
        layout.addLayout(btn_row)

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.motion_type)
        super().mousePressEvent(event)


class HomeScreen(QWidget):
    """Landing screen with 4 visual motion cards and RO/EN language switcher."""

    motion_selected = Signal(MotionType)
    language_changed = Signal(str)

    def __init__(self, tr: Translator, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.tr = tr
        self._cards: dict[MotionType, _MotionCard] = {}
        self._build_ui()
        self.retranslate()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 20, 28, 22)
        root.setSpacing(16)

        # Header row with language toggle
        header_row = QHBoxLayout()
        title_col = QVBoxLayout()
        title_col.setSpacing(4)
        self.heading_lbl = QLabel()
        self.heading_lbl.setObjectName("HomeHeading")
        self.subtitle_lbl = QLabel()
        self.subtitle_lbl.setObjectName("HomeSubtitle")
        title_col.addWidget(self.heading_lbl)
        title_col.addWidget(self.subtitle_lbl)
        header_row.addLayout(title_col, 1)

        lang_row = QHBoxLayout()
        lang_row.setSpacing(6)
        self.lang_lbl = QLabel()
        self.btn_ro = QPushButton("RO")
        self.btn_en = QPushButton("EN")
        self.btn_ro.clicked.connect(lambda: self.language_changed.emit("ro"))
        self.btn_en.clicked.connect(lambda: self.language_changed.emit("en"))
        lang_row.addWidget(self.lang_lbl)
        lang_row.addWidget(self.btn_ro)
        lang_row.addWidget(self.btn_en)
        header_row.addLayout(lang_row)
        root.addLayout(header_row)

        # 2x2 Grid of Motion Cards
        grid = QGridLayout()
        grid.setSpacing(16)

        card_specs = [
            (MotionType.FREE_FALL, "#1B365D", "1", 0, 0),
            (MotionType.VERTICAL_THROW, "#C53030", "2", 0, 1),
            (MotionType.HORIZONTAL_THROW, "#0F5156", "3", 1, 0),
            (MotionType.OBLIQUE_THROW, "#2563EB", "4", 1, 1),
        ]

        for mtype, color, badge, row, col in card_specs:
            card = _MotionCard(mtype, color, badge)
            card.clicked.connect(self.motion_selected.emit)
            grid.addWidget(card, row, col)
            self._cards[mtype] = card

        root.addLayout(grid, 1)

    def retranslate(self) -> None:
        tr = self.tr
        self.heading_lbl.setText(tr.t("home_heading"))
        self.subtitle_lbl.setText(tr.t("home_subtitle"))
        self.lang_lbl.setText(tr.t("language_label"))

        is_ro = tr.lang == "ro"
        self.btn_ro.setObjectName("LangButtonActive" if is_ro else "LangButtonInactive")
        self.btn_en.setObjectName("LangButtonInactive" if is_ro else "LangButtonActive")
        for btn in (self.btn_ro, self.btn_en):
            btn.style().unpolish(btn)
            btn.style().polish(btn)

        text_keys = {
            MotionType.FREE_FALL: ("motion_free_fall_title", "motion_free_fall_desc"),
            MotionType.VERTICAL_THROW: ("motion_vertical_throw_title", "motion_vertical_throw_desc"),
            MotionType.HORIZONTAL_THROW: ("motion_horizontal_throw_title", "motion_horizontal_throw_desc"),
            MotionType.OBLIQUE_THROW: ("motion_oblique_throw_title", "motion_oblique_throw_desc"),
        }
        for mtype, (t_key, d_key) in text_keys.items():
            card = self._cards[mtype]
            raw_title = tr.t(t_key)
            clean_title = raw_title.split(". ", 1)[1] if ". " in raw_title else raw_title
            card.title_lbl.setText(clean_title)
            card.desc_lbl.setText(tr.t(d_key))
            card.open_btn.setText(tr.t("open_simulation"))
