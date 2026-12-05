"""Modern, classroom-friendly light theme stylesheet for PySide6."""

APP_STYLESHEET = """
QMainWindow, QWidget {
    background-color: #F8FAFC;
    color: #0F172A;
    font-family: "Segoe UI", ".AppleSystemUIFont", "Helvetica Neue", "Inter", "Ubuntu", "Cantarell", "DejaVu Sans", sans-serif;
    font-size: 13px;
}

QFrame#TopBar {
    background-color: #FFFFFF;
    border-bottom: 1px solid #E2E8F0;
}

QFrame#BottomBar {
    background-color: #FFFFFF;
    border-top: 1px solid #E2E8F0;
}

QFrame#SidePanel {
    background-color: #FFFFFF;
    border-left: 1px solid #E2E8F0;
}

QFrame#MotionCard {
    background-color: #FFFFFF;
    border: 1.5px solid #CBD5E1;
    border-radius: 14px;
}

QFrame#MotionCard:hover {
    border: 2px solid #2563EB;
    background-color: #F8FAFF;
}

QLabel#HomeHeading {
    font-size: 26px;
    font-weight: 700;
    color: #1B365D;
}

QLabel#HomeSubtitle {
    font-size: 14px;
    color: #475569;
}

QLabel#CardTitle {
    font-size: 17px;
    font-weight: 700;
    color: #1B365D;
    background: transparent;
}

QLabel#CardDesc {
    font-size: 13px;
    color: #475569;
    background: transparent;
}

QLabel#PanelTitle {
    font-size: 15px;
    font-weight: 700;
    color: #1B365D;
}

QLabel#MutedHint {
    font-size: 11.5px;
    color: #64748B;
}

QPushButton {
    background-color: #F1F5F9;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 7px;
    padding: 6px 12px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #E2E8F0;
    border-color: #94A3B8;
}

QPushButton:pressed {
    background-color: #CBD5E1;
}

QPushButton#PrimaryButton {
    background-color: #2563EB;
    color: #FFFFFF;
    border: 1px solid #1D4ED8;
}

QPushButton#PrimaryButton:hover {
    background-color: #1D4ED8;
}

QPushButton#SuccessButton {
    background-color: #15803D;
    color: #FFFFFF;
    border: 1px solid #166534;
}

QPushButton#SuccessButton:hover {
    background-color: #166534;
}

QPushButton#LangButtonActive {
    background-color: #1B365D;
    color: #FFFFFF;
    border: 1px solid #1B365D;
    padding: 4px 10px;
}

QPushButton#LangButtonInactive {
    background-color: #F1F5F9;
    color: #334155;
    border: 1px solid #CBD5E1;
    padding: 4px 10px;
}

QComboBox, QDoubleSpinBox, QSpinBox {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 4px 8px;
    min-height: 24px;
}

QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #94A3B8;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
    outline: 0;
    padding: 4px;
}

QComboBox QAbstractItemView::item {
    min-height: 26px;
    padding: 4px 10px;
}

QPushButton#SpeedBtn {
    background-color: #F1F5F9;
    color: #334155;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 4px 8px;
    min-width: 44px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton#SpeedBtn:hover {
    background-color: #E2E8F0;
}

QPushButton#SpeedBtn:checked {
    background-color: #2563EB;
    color: #FFFFFF;
    border: 1px solid #1D4ED8;
}

QComboBox:focus, QDoubleSpinBox:focus {
    border: 1.5px solid #2563EB;
}

QGroupBox {
    font-weight: 700;
    color: #1E293B;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    margin-top: 10px;
    padding-top: 12px;
    background-color: #FFFFFF;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 5px;
}
"""
