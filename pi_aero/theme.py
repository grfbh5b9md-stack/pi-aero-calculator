"""全局字体、配色与样式表。"""

from __future__ import annotations

from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PySide6.QtWidgets import QApplication, QLabel, QWidget

UI_FONT_FAMILIES = [
    "Segoe UI",
    "Microsoft YaHei UI",
    "PingFang SC",
    "Hiragino Sans GB",
    "Noto Sans CJK SC",
    "Helvetica Neue",
    "Arial",
    "DejaVu Sans",
]
MONO_FONT_FAMILIES = [
    "Cascadia Mono",
    "Consolas",
    "Menlo",
    "SF Mono",
    "Noto Sans Mono",
    "DejaVu Sans Mono",
    "Liberation Mono",
    "Courier New",
]

INK = "#f2faff"
MUTED = "#93bde2"
DIM = "#6f99c1"
ACCENT = "#62d2ff"
SUCCESS = "#69f0b3"
WARNING = "#ffb86b"
DANGER = "#ff7b7b"


_FONT_FAMILY_CACHE: dict[tuple[str, ...], list[str]] = {}


def resolve_families(candidates: list[str]) -> list[str]:
    """只保留当前系统真实安装的字体，避免 Qt 反复解析缺失字体造成卡顿与告警。"""
    key = tuple(candidates)
    cached = _FONT_FAMILY_CACHE.get(key)
    if cached is not None:
        return cached
    installed = set(QFontDatabase.families())
    chosen = [name for name in candidates if name in installed]
    if not chosen:
        chosen = [candidates[-1]]
    _FONT_FAMILY_CACHE[key] = chosen
    return chosen


def ui_font(px: int, weight: QFont.Weight = QFont.Weight.Normal) -> QFont:
    font = QFont()
    font.setFamilies(resolve_families(UI_FONT_FAMILIES))
    font.setPixelSize(px)
    font.setWeight(weight)
    return font


def mono_font(px: int, weight: QFont.Weight = QFont.Weight.Normal) -> QFont:
    font = QFont()
    font.setFamilies(resolve_families(MONO_FONT_FAMILIES))
    font.setStyleHint(QFont.StyleHint.Monospace)
    font.setPixelSize(px)
    font.setWeight(weight)
    font.setFixedPitch(True)
    return font


def make_label(
    text: str = "",
    px: int = 13,
    color: str = INK,
    weight: QFont.Weight = QFont.Weight.Normal,
    *,
    spacing: float = 0.0,
    parent: QWidget | None = None,
) -> QLabel:
    label = QLabel(text, parent)
    font = ui_font(px, weight)
    if spacing:
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing)
    label.setFont(font)
    label.setStyleSheet(f"color: {color}; background: transparent;")
    return label


APP_STYLE = """
QToolTip {
    background-color: #0d2b4c;
    color: #eaf7ff;
    border: 1px solid #4c9fe2;
    border-radius: 4px;
    padding: 4px 8px;
    font-size: 12px;
}
QLineEdit#digitsInput {
    background-color: rgba(3, 15, 30, 205);
    border: 1px solid rgba(108, 184, 245, 90);
    border-bottom: 1px solid rgba(154, 219, 255, 140);
    border-radius: 8px;
    color: #f4fbff;
    padding: 0 10px;
    selection-background-color: #2c8fe6;
    selection-color: #ffffff;
}
QLineEdit#digitsInput:hover {
    border: 1px solid rgba(132, 206, 255, 150);
    background-color: rgba(4, 20, 40, 215);
}
QLineEdit#digitsInput:focus {
    border: 1px solid #70d4ff;
    background-color: rgba(4, 24, 46, 225);
}
QLineEdit#digitsInput:disabled {
    color: #7f9fbd;
    border: 1px solid rgba(108, 184, 245, 45);
    background-color: rgba(3, 13, 25, 170);
}
QTextEdit#resultText {
    background-color: rgba(2, 10, 21, 150);
    border: 1px solid rgba(102, 176, 236, 48);
    border-radius: 8px;
    color: #e9f6ff;
    padding: 10px 12px;
    selection-background-color: #2b8fe8;
    selection-color: #ffffff;
}
QTextEdit#resultText:focus {
    border: 1px solid rgba(108, 200, 255, 95);
}
QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 6px 2px 6px 0;
}
QScrollBar::handle:vertical {
    background: rgba(104, 188, 250, 105);
    border-radius: 4px;
    min-height: 36px;
}
QScrollBar::handle:vertical:hover {
    background: rgba(132, 210, 255, 185);
}
QScrollBar::handle:vertical:pressed {
    background: rgba(160, 224, 255, 225);
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
    background: transparent;
}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: transparent;
}
QScrollBar:horizontal {
    background: transparent;
    height: 9px;
    margin: 0 4px 2px 4px;
}
QScrollBar::handle:horizontal {
    background: rgba(104, 188, 250, 95);
    border-radius: 4px;
    min-width: 36px;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
    background: transparent;
}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background: transparent;
}
QSizeGrip {
    background: transparent;
    width: 18px;
    height: 18px;
}
QMessageBox {
    background-color: #0b2442;
}
QMessageBox QLabel {
    color: #eaf7ff;
}
"""


def apply_app_style(app: QApplication) -> None:
    app.setStyleSheet(APP_STYLE)
    app.setFont(ui_font(13))

    palette = QPalette()
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#eaf7ff"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#e9f6ff"))
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor("#5c86ac"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#2b8fe8"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#ffffff"))
    app.setPalette(palette)
