"""Aero 风格主窗口：无边框玻璃窗体、标题栏、计算控制与结果展示。"""

from __future__ import annotations

import sys
import threading
from pathlib import Path

from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QRectF,
    QStandardPaths,
    Qt,
    QThread,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QBrush,
    QCloseEvent,
    QColor,
    QFont,
    QIcon,
    QIntValidator,
    QKeySequence,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
    QShortcut,
    QTextBlockFormat,
    QTextCursor,
)
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSizeGrip,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from .core import (
    MAX_DECIMAL_PLACES,
    MIN_DECIMAL_PLACES,
    CalculationCancelled,
    PiCalculationError,
    PiResult,
    compute_pi,
)
from .theme import (
    DIM,
    MUTED,
    make_label,
    mono_font,
    ui_font,
)
from .widgets import (
    AeroButton,
    AeroProgressBar,
    CaptionButton,
    GlassCard,
    PiOrb,
    paint_pi_orb,
)

APP_NAME = "圆周率计算器 · Aero π"
APP_VERSION = "1.0.0"
SHADOW_MARGIN = 14
PRESETS = (100, 1_000, 10_000, 100_000, 1_000_000)


# ---------------------------------------------------------------------------
# 资源与格式化小工具
# ---------------------------------------------------------------------------
def resource_path(relative: str) -> Path:
    """在源码运行与 PyInstaller 打包环境中查找资源文件。"""
    candidates: list[Path] = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        base = Path(meipass)
        candidates.extend(
            [
                base / relative,
                base.parent / "Resources" / relative,
                Path(sys.executable).resolve().parent.parent / "Resources" / relative,
            ]
        )
    candidates.append(Path(__file__).resolve().parent.parent / relative)
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[0]


def format_duration(seconds: float) -> str:
    if seconds < 0.0005:
        return "<0.1 ms"
    if seconds < 1.0:
        ms = seconds * 1000.0
        return f"{ms:.1f} ms" if ms < 100 else f"{ms:.0f} ms"
    if seconds < 60.0:
        return f"{seconds:.2f} s"
    minutes = int(seconds // 60)
    return f"{minutes} 分 {seconds - minutes * 60:.1f} 秒"


def format_speed(digits_per_second: float) -> str:
    if digits_per_second >= 100_000_000:
        return f"{digits_per_second / 100_000_000:.2f} 亿位/秒"
    if digits_per_second >= 1_000_000:
        return f"{digits_per_second / 1_000_000:.2f} M 位/秒"
    return f"{digits_per_second:,.0f} 位/秒"


# ---------------------------------------------------------------------------
# 计算线程
# ---------------------------------------------------------------------------
class PiWorker(QThread):
    """在独立线程中运行纯 CPU 的 Chudnovsky 计算，保持界面流畅。"""

    progress = Signal(float)  # 0–100
    succeeded = Signal(object)  # PiResult
    failed = Signal(str)
    cancelled = Signal()

    def __init__(self, decimal_places: int, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.decimal_places = decimal_places
        self.cancel_event = threading.Event()

    def cancel(self) -> None:
        self.cancel_event.set()

    def run(self) -> None:  # noqa: D401
        try:
            def on_progress(fraction: float) -> None:
                self.progress.emit(round(fraction * 100.0, 2))

            result = compute_pi(
                self.decimal_places,
                cancel_event=self.cancel_event,
                progress=on_progress,
            )
            if self.cancel_event.is_set():
                self.cancelled.emit()
                return
            self.succeeded.emit(result)
        except CalculationCancelled:
            self.cancelled.emit()
        except MemoryError:
            self.failed.emit("内存不足，请减少小数位数后重试")
        except Exception as exc:  # pragma: no cover - 防御性兜底
            self.failed.emit(str(exc) or exc.__class__.__name__)


# ---------------------------------------------------------------------------
# 标题栏
# ---------------------------------------------------------------------------
class AeroTitleBar(QWidget):
    """玻璃标题栏：图标、标题、拖动、双击最大化以及三个 Win7 风格按钮。"""

    def __init__(self, window: "AeroPiWindow") -> None:
        super().__init__(window)
        self._window = window
        self._drag_offset: QPoint | None = None
        self.setFixedHeight(46)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMouseTracking(True)

        self.min_btn = CaptionButton("min", self)
        self.max_btn = CaptionButton("max", self)
        self.close_btn = CaptionButton("close", self)
        self.min_btn.setToolTip("最小化")
        self.max_btn.setToolTip("最大化")
        self.close_btn.setToolTip("关闭")

        self.min_btn.clicked.connect(window.showMinimized)
        self.max_btn.clicked.connect(window.toggle_maximize)
        self.close_btn.clicked.connect(window.close)

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        spacing = 2
        right = 11
        y = (self.height() - 28) // 2 + 1
        close_w = self.close_btn.width()
        other_w = self.max_btn.width()
        x = self.width() - right - close_w
        self.close_btn.move(x, y)
        x -= spacing + other_w
        self.max_btn.move(x, y)
        x -= spacing + other_w
        self.min_btn.move(x, y)

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        # 小 π 玻璃球 + 标题
        orb_size = 26.0
        paint_pi_orb(p, QRectF(14.0, (self.height() - orb_size) / 2.0, orb_size, orb_size))

        title = "圆周率计算器"
        badge = "AERO π"
        font = ui_font(14, QFont.Weight.DemiBold)
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.4)
        p.setFont(font)
        fm = p.fontMetrics()
        x = 48.0
        baseline_y = (self.height() + fm.ascent() - fm.descent()) / 2.0
        p.setPen(QColor(2, 20, 44, 140))
        p.drawText(QPointF(x, baseline_y + 1.2), title)
        p.setPen(QColor(244, 251, 255, 250))
        p.drawText(QPointF(x, baseline_y), title)

        # 标题右侧的细竖线与小标签
        sep_x = x + fm.horizontalAdvance(title) + 12.0
        p.setPen(QPen(QColor(220, 242, 255, 80), 1.0))
        p.drawLine(QPointF(sep_x, self.height() / 2.0 - 7.0), QPointF(sep_x, self.height() / 2.0 + 7.0))

        small = ui_font(9, QFont.Weight.DemiBold)
        small.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.6)
        p.setFont(small)
        sfm = p.fontMetrics()
        s_baseline = (self.height() + sfm.ascent() - sfm.descent()) / 2.0
        p.setPen(QColor(172, 224, 255, 185))
        p.drawText(QPointF(sep_x + 10.0, s_baseline), badge)

        # 标题栏下缘的玻璃高光
        grad = QLinearGradient(0, self.height() - 2.0, self.width(), self.height() - 2.0)
        grad.setColorAt(0.0, QColor(255, 255, 255, 0))
        grad.setColorAt(0.25, QColor(255, 255, 255, 55))
        grad.setColorAt(0.75, QColor(255, 255, 255, 32))
        grad.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.setPen(QPen(QBrush(grad), 1.0))
        p.drawLine(QPointF(14.0, self.height() - 1.5), QPointF(self.width() - 14.0, self.height() - 1.5))
        p.end()

    # 窗口拖动
    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = (
                event.globalPosition().toPoint() - self._window.frameGeometry().topLeft()
            )
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if (
            self._drag_offset is not None
            and event.buttons() & Qt.MouseButton.LeftButton
            and not self._window.isMaximized()
        ):
            self._window.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        self._drag_offset = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._window.toggle_maximize()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)


# ---------------------------------------------------------------------------
# 主体玻璃面板
# ---------------------------------------------------------------------------
class AeroBody(QWidget):
    """主内容面板：深蓝渐变、环境光、斜向反光与圆角边框。"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._maximized = False
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        self._grip = QSizeGrip(self)
        self._grip.setFixedSize(20, 20)
        self._grip.setToolTip("拖动调整窗口大小")
        self._grip.setStyleSheet("background: transparent;")

    def set_maximized(self, maximized: bool) -> None:
        self._maximized = maximized
        self._grip.setVisible(not maximized)
        self.update()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._grip.move(self.width() - 22, self.height() - 22)
        self._grip.raise_()

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        radius = 0.0 if self._maximized else 10.0
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(rect, radius, radius)

        base = QLinearGradient(0, 0, 0, h)
        base.setColorAt(0.00, QColor("#123a68"))
        base.setColorAt(0.34, QColor("#0b2749"))
        base.setColorAt(0.72, QColor("#071a33"))
        base.setColorAt(1.00, QColor("#040f1f"))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(base))
        p.drawPath(path)

        p.save()
        p.setClipPath(path)

        # 右上角蓝色环境光
        glow1 = QRadialGradient(QPointF(w - 40.0, 0.0), max(360.0, w * 0.46))
        glow1.setColorAt(0.0, QColor(58, 156, 245, 92))
        glow1.setColorAt(0.45, QColor(32, 112, 205, 38))
        glow1.setColorAt(1.0, QColor(20, 80, 160, 0))
        p.setBrush(QBrush(glow1))
        p.drawRect(QRectF(0, 0, w, h))

        # 左下角青色环境光
        glow2 = QRadialGradient(QPointF(0.0, h * 0.62), max(300.0, w * 0.42))
        glow2.setColorAt(0.0, QColor(22, 124, 190, 52))
        glow2.setColorAt(0.5, QColor(14, 80, 140, 22))
        glow2.setColorAt(1.0, QColor(10, 50, 100, 0))
        p.setBrush(QBrush(glow2))
        p.drawRect(QRectF(0, 0, w, h))

        # Aero 斜向玻璃反光
        sheen = QLinearGradient(w * 0.1, 0, w * 0.72, h * 0.95)
        sheen.setColorAt(0.0, QColor(255, 255, 255, 0))
        sheen.setColorAt(0.42, QColor(255, 255, 255, 16))
        sheen.setColorAt(0.50, QColor(255, 255, 255, 7))
        sheen.setColorAt(0.58, QColor(255, 255, 255, 15))
        sheen.setColorAt(0.66, QColor(255, 255, 255, 0))
        p.setBrush(QBrush(sheen))
        p.drawRect(QRectF(0, 0, w, h))

        # 右上方若隐若现的光环装饰（Aero 气泡感）
        p.setBrush(Qt.BrushStyle.NoBrush)
        cx, cy = w - 118.0, 48.0
        p.setPen(QPen(QColor(132, 208, 255, 26), 1.2))
        p.drawEllipse(QPointF(cx, cy), 86.0, 86.0)
        p.setPen(QPen(QColor(132, 208, 255, 16), 1.0))
        p.drawEllipse(QPointF(cx, cy), 64.0, 64.0)
        p.setPen(QPen(QColor(132, 208, 255, 12), 1.0))
        p.drawEllipse(QPointF(cx, cy), 44.0, 44.0)
        p.restore()

        # 边框与内高光
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(182, 228, 255, 86), 1.0))
        p.drawPath(path)

        hi = QLinearGradient(rect.left() + 12, 0, rect.right() - 12, 0)
        hi.setColorAt(0.0, QColor(255, 255, 255, 0))
        hi.setColorAt(0.35, QColor(255, 255, 255, 62))
        hi.setColorAt(0.7, QColor(255, 255, 255, 22))
        hi.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.setPen(QPen(QBrush(hi), 1.0))
        p.drawLine(QPointF(rect.left() + 10.0, rect.top() + 1.5), QPointF(rect.right() - 10.0, rect.top() + 1.5))

        # 右下角缩放手柄的装饰线
        if not self._maximized:
            p.setPen(QPen(QColor(164, 220, 255, 92), 1.25, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            bx, by = w - 8.0, h - 8.0
            for offset in (5.0, 10.0, 15.0):
                p.drawLine(QPointF(bx - offset, by), QPointF(bx, by - offset))
        p.end()


class StatBlock(QWidget):
    """结果指标块：上方小标题，下方数值。"""

    def __init__(self, caption: str, initial: str, width: int, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedWidth(width)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self._caption = make_label(caption, 11, DIM, QFont.Weight.Normal, spacing=0.5, parent=self)
        self._value = make_label(initial, 14, "#edf8ff", QFont.Weight.DemiBold, parent=self)
        layout.addWidget(self._caption)
        layout.addWidget(self._value)

    def set_value(self, text: str, tooltip: str = "") -> None:
        self._value.setText(text)
        if tooltip:
            self.setToolTip(tooltip)
            self._value.setToolTip(tooltip)


# ---------------------------------------------------------------------------
# 主窗口
# ---------------------------------------------------------------------------
class AeroPiWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowSystemMenuHint
            | Qt.WindowType.WindowMinMaxButtonsHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setWindowTitle(APP_NAME)
        self.setMinimumSize(980, 680)

        self._maximized = False
        self._layout_ready = False
        self._worker: PiWorker | None = None
        self._computing = False
        self._pending_digits = 0
        self._raw_value = ""
        self._result_digits = 0
        self._preset_buttons: list[tuple[int, AeroButton]] = []
        self._fade: QPropertyAnimation | None = None

        self._build_ui()
        self._position_window()
        self._set_window_icon()
        self._install_shortcuts()
        self._sync_window_state(force=True)

        self._auto_timer = QTimer(self)
        self._auto_timer.setSingleShot(True)
        self._auto_timer.timeout.connect(self._auto_start)
        self._auto_timer.start(420)

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        self._root = QVBoxLayout(self)
        self._root.setContentsMargins(SHADOW_MARGIN, SHADOW_MARGIN, SHADOW_MARGIN, SHADOW_MARGIN)
        self._root.setSpacing(0)

        self.title_bar = AeroTitleBar(self)
        self._root.addWidget(self.title_bar)

        self._body_holder = QWidget(self)
        self._body_holder.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._holder_layout = QHBoxLayout(self._body_holder)
        self._holder_layout.setContentsMargins(10, 0, 10, 10)
        self._holder_layout.setSpacing(0)
        self.body = AeroBody(self._body_holder)
        self._holder_layout.addWidget(self.body)
        self._root.addWidget(self._body_holder, 1)

        body_layout = QVBoxLayout(self.body)
        body_layout.setContentsMargins(26, 16, 26, 12)
        body_layout.setSpacing(13)

        body_layout.addWidget(self._build_hero())
        body_layout.addWidget(self._build_control_card())
        body_layout.addWidget(self._build_result_card(), 1)
        body_layout.addLayout(self._build_footer())

    def _build_hero(self) -> QWidget:
        hero = QWidget(self.body)
        hero.setFixedHeight(68)
        layout = QHBoxLayout(hero)
        layout.setContentsMargins(2, 0, 2, 0)
        layout.setSpacing(15)

        orb = PiOrb(64, hero)
        layout.addWidget(orb, 0, Qt.AlignmentFlag.AlignVCenter)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(3)
        self.hero_title = make_label("圆周率计算器", 26, "#f5fbff", QFont.Weight.Bold, spacing=0.6, parent=hero)
        self.hero_subtitle = make_label(
            "Chudnovsky 级数 · 整数二分拆分 · 任意精度，纯本地 CPU 运算",
            13,
            MUTED,
            parent=hero,
        )
        text_col.addWidget(self.hero_title)
        text_col.addWidget(self.hero_subtitle)
        layout.addLayout(text_col)
        layout.addStretch(1)

        badge = QLabel(
            '<span style="color:#6ff0b3;">●</span>&nbsp; 本地 CPU 运算 · 无需联网',
            hero,
        )
        badge.setTextFormat(Qt.TextFormat.RichText)
        badge.setFont(ui_font(12, QFont.Weight.DemiBold))
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setStyleSheet(
            "QLabel { color: #cdeaff; background-color: rgba(30, 104, 172, 86);"
            " border: 1px solid rgba(126, 208, 255, 112); border-radius: 15px;"
            " padding: 6px 14px; }"
        )
        badge.setToolTip("全部计算都在本机 CPU 上完成，不访问网络，也不会上传任何数据")
        layout.addWidget(badge, 0, Qt.AlignmentFlag.AlignVCenter)
        return hero

    def _build_control_card(self) -> QWidget:
        card = GlassCard("control", self.body)
        self.control_card = card
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 11, 18, 12)
        layout.setSpacing(9)

        # 标题行
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(9)
        header.addWidget(make_label("计算精度", 14, "#e4f4ff", QFont.Weight.DemiBold, parent=card))
        header.addWidget(make_label("自定义输出的小数位数", 12, DIM, parent=card))
        header.addStretch(1)
        header.addWidget(make_label("范围 1 – 1,000,000 位", 12, DIM, parent=card))
        layout.addLayout(header)

        # 控件行
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)

        self.minus_btn = AeroButton("−", "stepper", card, height=40, min_width=40, glyph="none")
        self.minus_btn.setFixedWidth(40)
        self.minus_btn.setToolTip("减少位数")
        self.minus_btn.clicked.connect(lambda: self._step_digits(-1))

        self.digits_input = QLineEdit("10000", card)
        self.digits_input.setObjectName("digitsInput")
        self.digits_input.setFixedSize(118, 40)
        self.digits_input.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.digits_input.setFont(mono_font(16, QFont.Weight.DemiBold))
        self.digits_input.setValidator(QIntValidator(MIN_DECIMAL_PLACES, MAX_DECIMAL_PLACES, self))
        self.digits_input.setMaxLength(7)
        self.digits_input.setAccessibleName("圆周率小数位数")
        self.digits_input.setToolTip("输入 1 – 1,000,000 之间的整数，按 Enter 开始计算")
        self.digits_input.returnPressed.connect(self.start_calculation)
        self.digits_input.textEdited.connect(self._on_input_edited)

        self.plus_btn = AeroButton("+", "stepper", card, height=40, min_width=40, glyph="none")
        self.plus_btn.setFixedWidth(40)
        self.plus_btn.setToolTip("增加位数")
        self.plus_btn.clicked.connect(lambda: self._step_digits(1))

        stepper = QHBoxLayout()
        stepper.setContentsMargins(0, 0, 0, 0)
        stepper.setSpacing(6)
        stepper.addWidget(self.minus_btn)
        stepper.addWidget(self.digits_input)
        stepper.addWidget(make_label("位小数", 13, "#b9daf6", QFont.Weight.DemiBold, parent=card))
        stepper.addWidget(self.plus_btn)
        row.addLayout(stepper)
        row.addSpacing(8)

        preset_row = QHBoxLayout()
        preset_row.setContentsMargins(0, 0, 0, 0)
        preset_row.setSpacing(6)
        self._preset_group = QButtonGroup(self)
        self._preset_group.setExclusive(True)
        for index, value in enumerate(PRESETS):
            chip = AeroButton(f"{value:,}", "chip", card, height=34, min_width=0, font_px=13, glyph="none")
            chip.setToolTip(f"计算小数点后 {value:,} 位")
            self._preset_group.addButton(chip, index)
            self._preset_buttons.append((value, chip))
            preset_row.addWidget(chip, 0, Qt.AlignmentFlag.AlignVCenter)
            chip.clicked.connect(lambda checked=False, v=value: self._on_preset_clicked(v))
        row.addLayout(preset_row)
        row.addStretch(1)

        self.start_btn = AeroButton("开始计算 π", "primary", card, height=44, min_width=160, glyph="play")
        self.start_btn.setToolTip("开始计算（Ctrl+Enter）")
        self.start_btn.clicked.connect(self._on_primary_clicked)
        row.addWidget(self.start_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addLayout(row)

        # 进度条与状态
        self.progress = AeroProgressBar(card)
        layout.addWidget(self.progress)

        status_row = QHBoxLayout()
        status_row.setContentsMargins(1, 0, 1, 0)
        status_row.setSpacing(7)
        self.status_dot = make_label("●", 10, "#7fb6e6", parent=card)
        self.status_label = make_label("正在准备…", 12, "#d2e8fc", parent=card)
        self.status_right = make_label("Chudnovsky 级数 · 整数二分拆分", 12, DIM, parent=card)
        status_row.addWidget(self.status_dot, 0, Qt.AlignmentFlag.AlignVCenter)
        status_row.addWidget(self.status_label, 0, Qt.AlignmentFlag.AlignVCenter)
        status_row.addStretch(1)
        status_row.addWidget(self.status_right, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addLayout(status_row)

        self._sync_preset_highlight(10_000)
        return card

    def _build_result_card(self) -> QWidget:
        card = GlassCard("result", self.body)
        self.result_card = card
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 12, 16, 14)
        layout.setSpacing(10)

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(10)

        accent = QFrame(card)
        accent.setFixedSize(3, 17)
        accent.setStyleSheet("background-color: #5ccbff; border-radius: 1px;")
        header.addWidget(accent, 0, Qt.AlignmentFlag.AlignVCenter)
        header.addWidget(make_label("计算结果", 16, "#f3fbff", QFont.Weight.Bold, parent=card))
        sub = make_label("每 10 位分组显示", 11, DIM, parent=card)
        sub.setContentsMargins(0, 4, 0, 0)
        header.addWidget(sub, 0, Qt.AlignmentFlag.AlignBottom)
        header.addStretch(1)

        self.stat_time = StatBlock("耗时", "—", 78, card)
        self.stat_speed = StatBlock("速度", "—", 124, card)
        self.stat_digits = StatBlock("小数位", "—", 80, card)
        self.stat_time.setToolTip("总耗时：包含级数计算、开方、十进制转换与分组排版")
        self.stat_speed.setToolTip("小数位数 ÷ 总耗时")
        self.stat_digits.setToolTip("本次输出的小数位数")
        for stat in (self.stat_time, self.stat_speed, self.stat_digits):
            header.addWidget(stat, 0, Qt.AlignmentFlag.AlignVCenter)

        header.addSpacing(2)
        sep = QFrame(card)
        sep.setFixedSize(1, 28)
        sep.setStyleSheet("background-color: rgba(126, 194, 248, 52);")
        header.addWidget(sep, 0, Qt.AlignmentFlag.AlignVCenter)

        self.copy_btn = AeroButton("复制结果", "secondary", card, height=34, min_width=92, font_px=12, glyph="copy")
        self.copy_btn.setFixedWidth(94)
        self.copy_btn.setToolTip("复制连续数字（不含空格与换行），快捷键 Ctrl+Shift+C")
        self.copy_btn.clicked.connect(self.copy_result)
        header.addWidget(self.copy_btn, 0, Qt.AlignmentFlag.AlignVCenter)

        self.save_btn = AeroButton("保存 TXT", "secondary", card, height=34, min_width=92, font_px=12, glyph="save")
        self.save_btn.setFixedWidth(94)
        self.save_btn.setToolTip("保存为 UTF-8 文本文件，快捷键 Ctrl+S")
        self.save_btn.clicked.connect(self.save_result)
        header.addWidget(self.save_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addLayout(header)

        self.result_text = QTextEdit(card)
        self.result_text.setObjectName("resultText")
        self.result_text.setReadOnly(True)
        self.result_text.setAcceptRichText(False)
        self.result_text.setUndoRedoEnabled(False)
        self.result_text.setFrameShape(QFrame.Shape.NoFrame)
        self.result_text.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
        self.result_text.setFont(mono_font(14))
        self.result_text.setTabChangesFocus(True)
        self.result_text.setPlaceholderText("点击「开始计算 π」，圆周率会显示在这里……")
        self.result_text.setAccessibleName("圆周率计算结果")
        self.result_text.setToolTip("显示时每 10 位分组；复制与保存的是连续数字。选中文字后也可按 Ctrl+C 复制。")
        self.result_text.document().setDocumentMargin(2)
        layout.addWidget(self.result_text, 1)

        self.copy_btn.setEnabled(False)
        self.save_btn.setEnabled(False)
        return card

    def _build_footer(self) -> QHBoxLayout:
        footer = QHBoxLayout()
        footer.setContentsMargins(4, 0, 20, 0)
        footer.setSpacing(8)
        left = make_label("AERO π CALCULATOR", 9, DIM, QFont.Weight.DemiBold, spacing=1.4, parent=self.body)
        right = make_label("Chudnovsky · Binary Splitting · 100% Local CPU", 10, DIM, parent=self.body)
        footer.addWidget(left)
        footer.addStretch(1)
        footer.addWidget(right)
        return footer

    def _position_window(self) -> None:
        screen = QApplication.primaryScreen()
        if screen is None:
            self.resize(1100, 790)
            return
        available = screen.availableGeometry()
        width = min(1120, max(980, available.width() - 80))
        height = min(800, max(680, available.height() - 64))
        self.resize(width, height)
        x = available.x() + (available.width() - width) // 2
        y = available.y() + max(0, (available.height() - height) // 2)
        self.move(x, y)

    def _set_window_icon(self) -> None:
        icon = QIcon()
        path = resource_path("assets/icon.png")
        if path.exists():
            pixmap = QPixmap(str(path))
            if not pixmap.isNull():
                icon.addPixmap(pixmap)
        if icon.isNull():
            pixmap = QPixmap(256, 256)
            pixmap.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pixmap)
            paint_pi_orb(painter, QRectF(16, 16, 224, 224))
            painter.end()
            icon.addPixmap(pixmap)
        self.setWindowIcon(icon)

    def _install_shortcuts(self) -> None:
        self._shortcut_run = QShortcut(QKeySequence("Ctrl+Return"), self)
        self._shortcut_run.activated.connect(self.start_calculation)
        self._shortcut_stop = QShortcut(QKeySequence("Escape"), self)
        self._shortcut_stop.activated.connect(self._on_escape)
        self._shortcut_copy = QShortcut(QKeySequence("Ctrl+Shift+C"), self)
        self._shortcut_copy.activated.connect(self.copy_result)
        self._shortcut_save = QShortcut(QKeySequence("Ctrl+S"), self)
        self._shortcut_save.activated.connect(self.save_result)

    # ------------------------------------------------------- 窗口与绘制
    def _sync_window_state(self, force: bool = False) -> None:
        if not hasattr(self, "_root"):
            return
        maximized = self.isMaximized()
        if not force and self._layout_ready and maximized == self._maximized:
            return
        self._maximized = maximized
        self._layout_ready = True
        margin = 0 if maximized else SHADOW_MARGIN
        self._root.setContentsMargins(margin, margin, margin, margin)
        side = 0 if maximized else 10
        bottom = 0 if maximized else 10
        self._holder_layout.setContentsMargins(side, 0, side, bottom)
        self.title_bar.setFixedHeight(42 if maximized else 46)
        self.title_bar.max_btn.set_restore_glyph(maximized)
        self.title_bar.max_btn.setToolTip("还原" if maximized else "最大化")
        self.body.set_maximized(maximized)
        self.update()

    def toggle_maximize(self) -> None:
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()
        self._sync_window_state()
        QTimer.singleShot(0, lambda: self._sync_window_state(force=True))

    def changeEvent(self, event) -> None:  # noqa: N802
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange and hasattr(self, "_root"):
            self._sync_window_state()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if self._fade is None:
            # 首次显示时淡入，避免突兀地弹出；同时不阻塞交互。
            self.setWindowOpacity(0.0)
            self._fade = QPropertyAnimation(self, b"windowOpacity", self)
            self._fade.setDuration(180)
            self._fade.setStartValue(0.0)
            self._fade.setEndValue(1.0)
            self._fade.setEasingCurve(QEasingCurve.Type.OutCubic)
            self._fade.start()

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        margin = 0 if self._maximized else SHADOW_MARGIN
        glass = QRectF(self.rect()).adjusted(margin, margin, -margin, -margin)

        if margin:
            # 多层半透明圆角矩形叠出柔和投影（无需系统毛玻璃 API，跨平台一致）
            for step in range(10, 0, -1):
                alpha = int(2 + (10 - step) * 2.0)
                halo = glass.adjusted(-step, -step + 2, step, step + 3)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(0, 6, 16, alpha))
                p.drawRoundedRect(halo, 13.0 + step, 13.0 + step)

        radius = 0.0 if self._maximized else 13.0
        path = QPainterPath()
        path.addRoundedRect(glass, radius, radius)

        # Aero 玻璃外框的蓝色渐变
        outer = QLinearGradient(glass.left(), glass.top(), glass.left() + glass.width() * 0.25, glass.bottom())
        outer.setColorAt(0.000, QColor(122, 188, 246, 244))
        outer.setColorAt(0.022, QColor(80, 142, 210, 242))
        outer.setColorAt(0.060, QColor(46, 98, 162, 245))
        outer.setColorAt(0.130, QColor(24, 62, 108, 248))
        outer.setColorAt(0.260, QColor(12, 38, 72, 250))
        outer.setColorAt(0.560, QColor(8, 26, 52, 251))
        outer.setColorAt(1.000, QColor(4, 14, 30, 252))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(outer))
        p.drawPath(path)

        p.save()
        p.setClipPath(path)

        # 顶部玻璃光泽
        top_gloss = QLinearGradient(0, glass.top(), 0, glass.top() + 60.0)
        top_gloss.setColorAt(0.0, QColor(255, 255, 255, 78))
        top_gloss.setColorAt(0.40, QColor(255, 255, 255, 22))
        top_gloss.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.setBrush(QBrush(top_gloss))
        p.drawRect(QRectF(glass.left(), glass.top(), glass.width(), 60.0))

        # 左上角冷白光斑
        glow = QRadialGradient(
            QPointF(glass.left() + glass.width() * 0.14, glass.top() + 4.0),
            max(220.0, glass.width() * 0.34),
        )
        glow.setColorAt(0.0, QColor(170, 228, 255, 52))
        glow.setColorAt(0.5, QColor(100, 182, 248, 16))
        glow.setColorAt(1.0, QColor(80, 160, 240, 0))
        p.setBrush(QBrush(glow))
        p.drawRect(QRectF(glass.left(), glass.top(), glass.width(), 90.0))

        # 标题栏区域的一道斜向反光
        sheen = QLinearGradient(glass.left() + glass.width() * 0.42, 0, glass.left() + glass.width() * 0.62, 0)
        sheen.setColorAt(0.0, QColor(255, 255, 255, 0))
        sheen.setColorAt(0.45, QColor(255, 255, 255, 38))
        sheen.setColorAt(0.55, QColor(255, 255, 255, 12))
        sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.setBrush(QBrush(sheen))
        p.drawRect(QRectF(glass.left(), glass.top(), glass.width(), 48.0))
        p.restore()

        # 外描边 + 内描边
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(232, 247, 255, 182), 1.1))
        p.drawPath(path)
        inner_path = QPainterPath()
        inner_path.addRoundedRect(glass.adjusted(1.6, 1.6, -1.6, -1.6), max(0.0, radius - 1.4), max(0.0, radius - 1.4))
        p.setPen(QPen(QColor(255, 255, 255, 46), 0.9))
        p.drawPath(inner_path)

        # 顶部镜面高光线
        line = QLinearGradient(glass.left() + radius, 0, glass.right() - radius, 0)
        line.setColorAt(0.0, QColor(255, 255, 255, 0))
        line.setColorAt(0.22, QColor(255, 255, 255, 190))
        line.setColorAt(0.55, QColor(255, 255, 255, 96))
        line.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.setPen(QPen(QBrush(line), 1.3))
        y = glass.top() + 1.4
        p.drawLine(QPointF(glass.left() + radius, y), QPointF(glass.right() - radius, y))
        p.end()

    # --------------------------------------------------------- 输入交互
    def _parse_digits(self) -> int | None:
        text = self.digits_input.text().strip().replace(",", "").replace(" ", "")
        try:
            value = int(text)
        except ValueError:
            return None
        if value < MIN_DECIMAL_PLACES or value > MAX_DECIMAL_PLACES:
            return None
        return value

    def _preset_button_for(self, value: int) -> AeroButton | None:
        for preset_value, button in self._preset_buttons:
            if preset_value == value:
                return button
        return None

    def _sync_preset_highlight(self, value: int | None) -> None:
        self._preset_group.setExclusive(False)
        for preset_value, button in self._preset_buttons:
            button.setChecked(value is not None and preset_value == value)
        self._preset_group.setExclusive(True)

    def _on_input_edited(self, text: str) -> None:
        if self._computing:
            return
        try:
            value = int(text)
        except ValueError:
            value = None
        if value is not None and MIN_DECIMAL_PLACES <= value <= MAX_DECIMAL_PLACES:
            self._sync_preset_highlight(value)
            self._show_idle_selection(value)
        else:
            self._sync_preset_highlight(None)

    def _show_idle_selection(self, value: int) -> None:
        if self._computing:
            return
        self._set_status(
            f"已选择 {value:,} 位小数，点击「开始计算 π」",
            "idle",
            "Chudnovsky 级数 · 整数二分拆分",
        )

    def _step_digits(self, direction: int) -> None:
        if self._computing:
            return
        current = self._parse_digits()
        if current is None:
            current = 100
        step = 10 ** max(0, len(str(current)) - 2)
        new_value = max(MIN_DECIMAL_PLACES, min(MAX_DECIMAL_PLACES, current + direction * step))
        self.digits_input.setText(str(new_value))
        self.digits_input.setFocus()
        self.digits_input.setCursorPosition(len(str(new_value)))
        self._sync_preset_highlight(new_value)
        self._show_idle_selection(new_value)

    def _on_preset_clicked(self, value: int) -> None:
        if self._computing:
            return
        self.digits_input.setText(str(value))
        self._sync_preset_highlight(value)
        self.start_calculation()

    def _on_primary_clicked(self) -> None:
        if self._computing:
            self.stop_calculation()
        else:
            self.start_calculation()

    def _on_escape(self) -> None:
        if self._computing:
            self.stop_calculation()

    def _set_status(self, text: str, tone: str = "idle", right: str | None = None) -> None:
        colors = {
            "idle": "#7fb6e6",
            "busy": "#5fd2ff",
            "success": "#69f0b3",
            "warn": "#ffb86b",
            "error": "#ff7b7b",
        }
        self.status_dot.setStyleSheet(f"color: {colors.get(tone, colors['idle'])}; background: transparent;")
        self.status_label.setText(text)
        if right is not None:
            self.status_right.setText(right)

    # --------------------------------------------------------- 计算流程
    def _auto_start(self) -> None:
        if self.isVisible() and not self._computing and self._worker is None:
            self.start_calculation()

    def start_calculation(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            return
        digits = self._parse_digits()
        if digits is None:
            self._set_status(
                f"请输入 {MIN_DECIMAL_PLACES:,} – {MAX_DECIMAL_PLACES:,} 之间的整数",
                "error",
                "位数不合法",
            )
            self.digits_input.setFocus()
            self.digits_input.selectAll()
            return

        normalized = str(digits)
        if self.digits_input.text() != normalized:
            self.digits_input.setText(normalized)
        self._sync_preset_highlight(digits)

        self._computing = True
        self._pending_digits = digits
        self._set_controls_busy(True)
        self._set_status(f"正在计算 {digits:,} 位小数 · 准备中", "busy", "初始化整数精度")
        self.progress.begin()

        worker = PiWorker(digits, self)
        worker.progress.connect(self._on_progress)
        worker.succeeded.connect(self._on_success)
        worker.failed.connect(self._on_failed)
        worker.cancelled.connect(self._on_cancelled)
        worker.finished.connect(self._on_worker_finished)
        self._worker = worker
        worker.start()

    def stop_calculation(self) -> None:
        worker = self._worker
        if not self._computing or worker is None:
            return
        worker.cancel()
        self.start_btn.setEnabled(False)
        self.start_btn.setText("正在停止…")
        self.start_btn.set_glyph("none")
        self._set_status("正在停止计算…", "warn", "等待当前大整数运算结束")

    def _set_controls_busy(self, busy: bool) -> None:
        self.digits_input.setEnabled(not busy)
        self.minus_btn.setEnabled(not busy)
        self.plus_btn.setEnabled(not busy)
        for _value, chip in self._preset_buttons:
            chip.setEnabled(not busy)

        if busy:
            self.start_btn.setEnabled(True)
            self.start_btn.set_kind("stop", glyph="stop")
            self.start_btn.setText("停止计算")
            self.start_btn.setToolTip("停止当前计算（Esc）")
            self.copy_btn.setEnabled(False)
            self.save_btn.setEnabled(False)
        else:
            self.start_btn.setEnabled(True)
            self.start_btn.set_kind("primary", glyph="play")
            self.start_btn.setText("开始计算 π")
            self.start_btn.setToolTip("开始计算（Ctrl+Enter）")
            has_result = bool(self._raw_value)
            self.copy_btn.setEnabled(has_result)
            self.save_btn.setEnabled(has_result)

    def _on_progress(self, percent: float) -> None:
        if not self._computing:
            return
        self.progress.set_value(percent)
        if percent < 1.0:
            stage = "初始化整数精度"
        elif percent < 93.5:
            stage = "Chudnovsky 二分拆分"
        elif percent < 96.5:
            stage = "整数开平方 √10005"
        elif percent < 98.0:
            stage = "十进制转换"
        else:
            stage = "分组排版结果"
        self._set_status(f"正在计算 {self._pending_digits:,} 位小数 · {percent:.0f}%", "busy", stage)

    def _on_success(self, result: PiResult) -> None:
        self._computing = False
        self._raw_value = result.value
        self._result_digits = result.decimal_places

        self.progress.set_value(100.0)
        self.progress.set_busy(False)
        self._apply_result_text(result.display)
        self.stat_time.set_value(format_duration(result.elapsed_seconds))
        self.stat_speed.set_value(format_speed(result.digits_per_second))
        self.stat_digits.set_value(f"{result.decimal_places:,}")
        self._set_controls_busy(False)
        self._set_status(
            f"计算完成 · 已生成 {result.decimal_places:,} 位小数",
            "success",
            f"Chudnovsky · {result.terms:,} 项 · 含 {result.guard_digits} 位保护精度",
        )

    def _apply_result_text(self, display: str) -> None:
        edit = self.result_text
        edit.setUpdatesEnabled(False)
        try:
            edit.setPlainText(display)
            if display:
                cursor = QTextCursor(edit.document())
                cursor.select(QTextCursor.SelectionType.Document)
                block_format = QTextBlockFormat()
                block_format.setLineHeight(158.0, QTextBlockFormat.LineHeightTypes.ProportionalHeight.value)
                block_format.setTopMargin(1.0)
                block_format.setBottomMargin(1.0)
                cursor.mergeBlockFormat(block_format)
                cursor.clearSelection()
                cursor.setPosition(0)
                edit.setTextCursor(cursor)
        finally:
            edit.setUpdatesEnabled(True)
        QTimer.singleShot(0, lambda: edit.verticalScrollBar().setValue(0))

    def _on_failed(self, message: str) -> None:
        self._computing = False
        self.progress.clear()
        self._set_controls_busy(False)
        self._set_status(f"计算失败：{message}", "error", "请调整位数后重试")
        self._focus_digits_input()

    def _on_cancelled(self) -> None:
        self._computing = False
        self.progress.clear()
        self._set_controls_busy(False)
        right = "当前结果保持不变" if self._raw_value else "未生成结果"
        self._set_status("已取消计算", "warn", right)
        self._focus_digits_input()

    def _focus_digits_input(self) -> None:
        """取消或失败后把焦点送回位数输入框，方便直接修改再算。"""
        if self.digits_input.isEnabled():
            self.digits_input.setFocus()
            self.digits_input.selectAll()

    def _on_worker_finished(self) -> None:
        worker = self.sender()
        if worker is self._worker:
            self._worker = None
        if isinstance(worker, QThread):
            worker.deleteLater()

    # --------------------------------------------------------- 复制与保存
    def _flash_button(self, button: AeroButton, text: str, restore: str, delay_ms: int = 1400) -> None:
        button.setText(text)
        QTimer.singleShot(delay_ms, lambda: button.setText(restore))

    def copy_result(self) -> None:
        if not self._raw_value or self._computing:
            return
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(self._raw_value)
        self._flash_button(self.copy_btn, "已复制", "复制结果")

    def save_result(self) -> None:
        if not self._raw_value or self._computing:
            return
        digits = self._result_digits
        documents = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)
        base_dir = Path(documents) if documents else Path.home()
        if not base_dir.exists():
            base_dir = Path.home()
        default_path = str(base_dir / f"pi_{digits}_digits.txt")
        path, _selected = QFileDialog.getSaveFileName(
            self,
            "保存圆周率结果",
            default_path,
            "文本文件 (*.txt);;所有文件 (*)",
        )
        if not path:
            return
        target = Path(path)
        if not target.suffix:
            target = target.with_suffix(".txt")
        try:
            target.write_text(self._raw_value + "\n", encoding="utf-8")
        except OSError as exc:
            reason = exc.strerror or str(exc)
            self._set_status(f"保存失败：{reason}", "error")
            self._flash_button(self.save_btn, "保存失败", "保存 TXT", 1800)
            return
        self._flash_button(self.save_btn, "已保存", "保存 TXT", 1600)
        self._set_status(f"已保存到 {target.name}", "success")

    # --------------------------------------------------------- 窗口关闭
    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        self._auto_timer.stop()
        if self._fade is not None:
            self._fade.stop()
        worker = self._worker
        if worker is not None and worker.isRunning():
            worker.cancel()
            if not worker.wait(8000):  # 给正在进行的十进制转换留出收尾时间
                worker.terminate()
                worker.wait(500)
        self._worker = None
        event.accept()
