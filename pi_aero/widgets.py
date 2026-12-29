"""自绘的 Aero 风格控件：玻璃按钮、标题栏按钮、π 玻璃球、进度条、玻璃面板。"""

from __future__ import annotations

import math
from typing import Optional, Sequence

from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QEvent,
    QPointF,
    QPropertyAnimation,
    QRectF,
    QSize,
    Qt,
    QTimer,
)
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetricsF,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import QFrame, QPushButton, QSizePolicy, QWidget

RGBA = tuple[int, int, int, int]


def rgba(r: int, g: int, b: int, a: int = 255) -> QColor:
    return QColor(r, g, b, a)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_color(c1: RGBA, c2: RGBA, t: float) -> QColor:
    return QColor(
        int(round(lerp(c1[0], c2[0], t))),
        int(round(lerp(c1[1], c2[1], t))),
        int(round(lerp(c1[2], c2[2], t))),
        int(round(lerp(c1[3], c2[3], t))),
    )


def paint_pi_orb(painter: QPainter, rect: QRectF) -> None:
    """绘制一颗带高光与内发光的 Aero 玻璃球，中央为白色 π。"""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    s = min(rect.width(), rect.height())
    cx = rect.center().x()
    cy = rect.center().y()
    orb = QRectF(cx - s / 2, cy - s / 2, s, s)

    # 外发光光晕
    glow = QRadialGradient(QPointF(cx, cy), s * 0.62)
    glow.setColorAt(0.0, rgba(78, 186, 255, 105))
    glow.setColorAt(0.58, rgba(55, 158, 245, 70))
    glow.setColorAt(0.82, rgba(40, 130, 230, 22))
    glow.setColorAt(1.0, rgba(30, 110, 220, 0))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QBrush(glow))
    painter.drawEllipse(QRectF(cx - s * 0.66, cy - s * 0.66, s * 1.32, s * 1.32))

    # 球体主渐变
    focus = QPointF(cx - s * 0.20, cy - s * 0.26)
    body = QRadialGradient(focus, s * 1.02, focus)
    body.setColorAt(0.00, QColor("#e3f9ff"))
    body.setColorAt(0.16, QColor("#9be7ff"))
    body.setColorAt(0.42, QColor("#41b2f7"))
    body.setColorAt(0.72, QColor("#1672ce"))
    body.setColorAt(0.92, QColor("#0b4694"))
    body.setColorAt(1.00, QColor("#062a62"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QBrush(body))
    painter.drawEllipse(orb)

    # 球内底部反射光
    painter.save()
    clip = QPainterPath()
    clip.addEllipse(orb)
    painter.setClipPath(clip)
    lower = QRadialGradient(
        QPointF(cx, cy + s * 0.46), s * 0.55, QPointF(cx, cy + s * 0.46)
    )
    lower.setColorAt(0.0, rgba(92, 214, 255, 105))
    lower.setColorAt(0.55, rgba(60, 170, 255, 35))
    lower.setColorAt(1.0, rgba(30, 120, 220, 0))
    painter.setBrush(QBrush(lower))
    painter.drawEllipse(QRectF(cx - s * 0.55, cy + s * 0.02, s * 1.10, s * 0.92))

    # 顶部玻璃高光（一片斜向的椭圆反射）
    painter.save()
    painter.translate(cx - s * 0.03, cy - s * 0.30)
    painter.rotate(-16)
    gloss = QLinearGradient(QPointF(0, -s * 0.24), QPointF(0, s * 0.16))
    gloss.setColorAt(0.0, rgba(255, 255, 255, 190))
    gloss.setColorAt(0.55, rgba(255, 255, 255, 60))
    gloss.setColorAt(1.0, rgba(255, 255, 255, 0))
    painter.setBrush(QBrush(gloss))
    painter.drawEllipse(QRectF(-s * 0.33, -s * 0.25, s * 0.66, s * 0.37))
    painter.restore()

    # 左上角小亮点
    spec = QRadialGradient(
        QPointF(cx - s * 0.24, cy - s * 0.29), s * 0.13,
        QPointF(cx - s * 0.24, cy - s * 0.29),
    )
    spec.setColorAt(0.0, rgba(255, 255, 255, 200))
    spec.setColorAt(0.5, rgba(255, 255, 255, 70))
    spec.setColorAt(1.0, rgba(255, 255, 255, 0))
    painter.setBrush(QBrush(spec))
    painter.drawEllipse(QPointF(cx - s * 0.24, cy - s * 0.29), s * 0.15, s * 0.10)
    painter.restore()

    # 外缘亮边 + 底部暗边
    painter.setBrush(Qt.BrushStyle.NoBrush)
    rim = QLinearGradient(orb.topLeft(), orb.bottomRight())
    rim.setColorAt(0.0, rgba(255, 255, 255, 185))
    rim.setColorAt(0.45, rgba(200, 238, 255, 45))
    rim.setColorAt(1.0, rgba(2, 22, 58, 185))
    painter.setPen(QPen(QBrush(rim), max(1.0, s * 0.028)))
    painter.drawEllipse(orb.adjusted(s * 0.018, s * 0.018, -s * 0.018, -s * 0.018))

    # 中央 π 字符（阴影 + 白色）
    font = QFont()
    font.setFamilies(["Georgia", "Cambria Math", "Times New Roman", "DejaVu Serif"])
    font.setPixelSize(max(8, int(round(s * 0.66))))
    font.setWeight(QFont.Weight.Bold)
    painter.setFont(font)
    fm = QFontMetricsF(font)
    br = fm.tightBoundingRect("π")
    tx = cx - br.center().x()
    ty = cy - br.center().y() + s * 0.015
    painter.setPen(QColor(2, 28, 68, 135))
    painter.drawText(QPointF(tx, ty + s * 0.035), "π")
    text_grad = QLinearGradient(tx, ty - br.height() / 2, tx, ty + br.height() / 2)
    text_grad.setColorAt(0.0, QColor("#ffffff"))
    text_grad.setColorAt(0.55, QColor("#f4fcff"))
    text_grad.setColorAt(1.0, QColor("#bfe9ff"))
    painter.setPen(QPen(QBrush(text_grad), 0.8))
    painter.drawText(QPointF(tx, ty), "π")

    painter.restore()


class PiOrb(QWidget):
    """单独使用的 π 玻璃球控件。"""

    def __init__(self, size: int = 64, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setFixedSize(size, size)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAccessibleName("π 玻璃球徽标")

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        paint_pi_orb(p, QRectF(self.rect()))
        p.end()


# ---------------------------------------------------------------------------
# 调色板
# ---------------------------------------------------------------------------
_PRIMARY_BASE: Sequence[tuple[float, RGBA]] = (
    (0.00, (172, 238, 255, 255)),
    (0.16, (93, 207, 255, 255)),
    (0.46, (40, 166, 246, 255)),
    (0.50, (26, 134, 228, 255)),
    (0.86, (16, 100, 192, 255)),
    (1.00, (11, 77, 156, 255)),
)
_PRIMARY_HOVER: Sequence[tuple[float, RGBA]] = (
    (0.00, (208, 247, 255, 255)),
    (0.18, (122, 222, 255, 255)),
    (0.46, (62, 185, 255, 255)),
    (0.50, (42, 152, 242, 255)),
    (0.86, (21, 118, 212, 255)),
    (1.00, (14, 92, 176, 255)),
)
_PRIMARY_PRESSED: Sequence[tuple[float, RGBA]] = (
    (0.00, (42, 144, 218, 255)),
    (0.50, (23, 111, 190, 255)),
    (1.00, (10, 68, 138, 255)),
)

_STOP_BASE: Sequence[tuple[float, RGBA]] = (
    (0.00, (255, 202, 168, 255)),
    (0.18, (255, 146, 106, 255)),
    (0.46, (246, 95, 68, 255)),
    (0.50, (229, 68, 48, 255)),
    (0.86, (194, 44, 32, 255)),
    (1.00, (158, 30, 24, 255)),
)
_STOP_HOVER: Sequence[tuple[float, RGBA]] = (
    (0.00, (255, 224, 204, 255)),
    (0.18, (255, 170, 132, 255)),
    (0.46, (255, 118, 88, 255)),
    (0.50, (243, 88, 64, 255)),
    (0.86, (212, 56, 40, 255)),
    (1.00, (176, 38, 28, 255)),
)
_STOP_PRESSED: Sequence[tuple[float, RGBA]] = (
    (0.00, (210, 74, 52, 255)),
    (0.50, (178, 46, 34, 255)),
    (1.00, (136, 26, 20, 255)),
)

_SECONDARY_BASE: Sequence[tuple[float, RGBA]] = (
    (0.00, (114, 178, 240, 108)),
    (0.46, (44, 104, 168, 140)),
    (0.50, (27, 76, 132, 158)),
    (1.00, (11, 38, 72, 196)),
)
_SECONDARY_HOVER: Sequence[tuple[float, RGBA]] = (
    (0.00, (166, 220, 255, 148)),
    (0.46, (70, 142, 214, 168)),
    (0.50, (44, 109, 176, 184)),
    (1.00, (18, 58, 104, 216)),
)
_SECONDARY_PRESSED: Sequence[tuple[float, RGBA]] = (
    (0.00, (26, 76, 130, 190)),
    (1.00, (8, 28, 56, 218)),
)

_CHIP_BASE: Sequence[tuple[float, RGBA]] = (
    (0.00, (112, 170, 232, 66)),
    (0.48, (42, 96, 156, 100)),
    (0.52, (25, 72, 124, 118)),
    (1.00, (10, 34, 66, 158)),
)
_CHIP_HOVER: Sequence[tuple[float, RGBA]] = (
    (0.00, (156, 212, 255, 100)),
    (0.48, (62, 132, 204, 132)),
    (0.52, (40, 100, 164, 148)),
    (1.00, (16, 52, 96, 178)),
)
_CHIP_CHECKED_BASE: Sequence[tuple[float, RGBA]] = (
    (0.00, (152, 232, 255, 255)),
    (0.20, (76, 190, 255, 255)),
    (0.48, (36, 151, 238, 255)),
    (0.52, (24, 122, 212, 255)),
    (1.00, (12, 82, 160, 255)),
)
_CHIP_CHECKED_HOVER: Sequence[tuple[float, RGBA]] = (
    (0.00, (190, 242, 255, 255)),
    (0.20, (102, 206, 255, 255)),
    (0.48, (54, 170, 250, 255)),
    (0.52, (36, 138, 226, 255)),
    (1.00, (18, 96, 180, 255)),
)

_DISABLED_STOPS: Sequence[tuple[float, RGBA]] = (
    (0.00, (96, 132, 170, 52)),
    (0.50, (46, 78, 114, 68)),
    (1.00, (24, 48, 78, 92)),
)


class AeroButton(QPushButton):
    """Aero 玻璃质感按钮。

    kind: primary（主操作，蓝色玻璃）/ stop（停止，红橙玻璃）/
          secondary（次级玻璃按钮）/ chip（胶囊形预设按钮）/ stepper（步进按钮）
    glyph: 可选小图标：play / stop / copy / save / none
    """

    def __init__(
        self,
        text: str = "",
        kind: str = "secondary",
        parent: Optional[QWidget] = None,
        *,
        height: int = 38,
        min_width: int = 0,
        font_px: Optional[int] = None,
        glyph: Optional[str] = None,
        chip: bool = False,
    ) -> None:
        super().__init__(text, parent)
        self._kind = kind
        self._hover = 0.0
        self._glyph = glyph
        self._font_px = font_px or {
            "primary": 15,
            "stop": 15,
            "secondary": 13,
            "chip": 13,
            "stepper": 19,
        }.get(kind, 13)
        self._min_width = min_width
        self._fixed_height = height
        self._is_chip = chip or kind == "chip"

        self.setFixedHeight(height)
        if min_width:
            self.setMinimumWidth(min_width)
        if self._is_chip:
            self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setFont(self._make_font())

        self._hover_anim = QPropertyAnimation(self, b"hover", self)
        self._hover_anim.setDuration(140)
        self._hover_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    # -- 属性 ---------------------------------------------------------------
    def _get_hover(self) -> float:
        return self._hover

    def _set_hover(self, value: float) -> None:
        self._hover = max(0.0, min(1.0, value))
        self.update()

    hover = Property(float, _get_hover, _set_hover)

    def _make_font(self) -> QFont:
        font = QFont(self.font())
        font.setPixelSize(self._font_px)
        font.setWeight(
            QFont.Weight.Bold
            if self._kind in ("primary", "stop") or self._is_chip
            else QFont.Weight.DemiBold
        )
        return font

    def set_kind(self, kind: str, glyph: Optional[str] = None) -> None:
        self._kind = kind
        if glyph is not None:
            self._glyph = glyph
        self._font_px = {
            "primary": 15,
            "stop": 15,
            "secondary": 13,
            "chip": 13,
            "stepper": 19,
        }.get(kind, self._font_px)
        self.setFont(self._make_font())
        self.update()

    def set_glyph(self, glyph: Optional[str]) -> None:
        self._glyph = glyph
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        fm = QFontMetricsF(self._make_font())
        text_w = fm.horizontalAdvance(self.text())
        icon_w = 22 if (self._glyph and self._glyph != "none") else 0
        pad = 44 if self._kind in ("primary", "stop") else 32
        if self._is_chip:
            pad = 26
        width = max(self._min_width, int(math.ceil(text_w + icon_w + pad)))
        return QSize(width, self._fixed_height)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return self.sizeHint()

    # -- 交互 ---------------------------------------------------------------
    def enterEvent(self, event) -> None:  # noqa: N802
        if self.isEnabled():
            self._animate_hover(1.0)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._animate_hover(0.0)
        super().leaveEvent(event)

    def _animate_hover(self, target: float) -> None:
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover)
        self._hover_anim.setEndValue(target)
        self._hover_anim.start()

    def changeEvent(self, event) -> None:  # noqa: N802
        super().changeEvent(event)
        if event.type() == QEvent.Type.EnabledChange and not self.isEnabled():
            self._hover_anim.stop()
            self._hover = 0.0
            self.update()

    # -- 绘制 ---------------------------------------------------------------
    def _stops(self) -> tuple[Sequence[tuple[float, RGBA]], float, float, float]:
        """返回 (渐变停靠点, 顶部高光透明度, 边框透明度, 外发光强度)。"""
        kind = self._kind
        hv = self._hover if self.isEnabled() else 0.0
        if kind in ("primary", "stop"):
            if not self.isEnabled():
                return _DISABLED_STOPS, 0.0, 40.0, 0.0
            base = _PRIMARY_BASE if kind == "primary" else _STOP_BASE
            hover = _PRIMARY_HOVER if kind == "primary" else _STOP_HOVER
            pressed = _PRIMARY_PRESSED if kind == "primary" else _STOP_PRESSED
            if self.isDown():
                return pressed, 14.0, 120.0, 0.2
            stops = [(pos, tuple(lerp_color(b, h, hv).getRgb())) for (pos, b), (_, h) in zip(base, hover)]
            return stops, 50.0 + 22.0 * hv, 150.0 + 70.0 * hv, hv

        if kind == "stepper":
            if not self.isEnabled():
                return _DISABLED_STOPS, 0.0, 40.0, 0.0
            base = _SECONDARY_BASE
            hover = _SECONDARY_HOVER
            pressed = _SECONDARY_PRESSED
            if self.isDown():
                return pressed, 12.0, 110.0, 0.0
            stops = [(pos, tuple(lerp_color(b, h, hv).getRgb())) for (pos, b), (_, h) in zip(base, hover)]
            return stops, 42.0 + 22.0 * hv, 92.0 + 70.0 * hv, hv * 0.35

        if self._is_chip:
            if not self.isEnabled():
                return _DISABLED_STOPS, 0.0, 40.0, 0.0
            if self.isChecked():
                if self.isDown():
                    return _CHIP_CHECKED_BASE, 34.0, 195.0, 0.8
                stops = [
                    (pos, tuple(lerp_color(b, h, hv).getRgb()))
                    for (pos, b), (_, h) in zip(_CHIP_CHECKED_BASE, _CHIP_CHECKED_HOVER)
                ]
                return stops, 62.0 + 16.0 * hv, 190.0 + 50.0 * hv, 0.65 + 0.35 * hv
            if self.isDown():
                return _SECONDARY_PRESSED, 12.0, 110.0, 0.0
            stops = [
                (pos, tuple(lerp_color(b, h, hv).getRgb()))
                for (pos, b), (_, h) in zip(_CHIP_BASE, _CHIP_HOVER)
            ]
            return stops, 36.0 + 20.0 * hv, 82.0 + 72.0 * hv, hv * 0.3

        # secondary
        if not self.isEnabled():
            return _DISABLED_STOPS, 0.0, 40.0, 0.0
        if self.isDown():
            return _SECONDARY_PRESSED, 10.0, 110.0, 0.0
        stops = [
            (pos, tuple(lerp_color(b, h, hv).getRgb()))
            for (pos, b), (_, h) in zip(_SECONDARY_BASE, _SECONDARY_HOVER)
        ]
        return stops, 42.0 + 22.0 * hv, 90.0 + 75.0 * hv, hv * 0.35

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        enabled = self.isEnabled()
        pressed = self.isDown() and enabled
        rect = QRectF(self.rect()).adjusted(1.2, 1.2, -1.2, -1.2)
        radius = 8.0 if self._kind in ("primary", "stop") else 7.0
        if self._is_chip:
            radius = rect.height() / 2.0

        stops, gloss_alpha, border_alpha, glow = self._stops()

        path = QPainterPath()
        path.addRoundedRect(rect, radius, radius)

        # 外发光（悬停/选中时）
        if glow > 0.01 and enabled:
            glow_color = (
                rgba(88, 196, 255, int(78 * glow))
                if self._kind != "stop"
                else rgba(255, 116, 88, int(78 * glow))
            )
            p.setPen(QPen(glow_color, 2.6))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(rect, radius, radius)

        grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        for pos, color in stops:
            grad.setColorAt(pos, QColor(*color))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(grad))
        p.drawPath(path)

        # 玻璃高光：上半部分的柔和反光 + 斜向光带
        p.save()
        p.setClipPath(path)
        top_h = rect.height() * 0.50
        top_rect = QRectF(rect.left(), rect.top(), rect.width(), top_h)
        gloss = QLinearGradient(top_rect.topLeft(), top_rect.bottomLeft())
        gloss.setColorAt(0.0, rgba(255, 255, 255, int(gloss_alpha)))
        gloss.setColorAt(0.55, rgba(255, 255, 255, int(gloss_alpha * 0.28)))
        gloss.setColorAt(1.0, rgba(255, 255, 255, 0))
        p.setBrush(QBrush(gloss))
        p.drawRect(top_rect)

        if self._kind in ("primary", "stop") or (self._is_chip and self.isChecked()):
            # 左上方斜向反光条
            sheen = QLinearGradient(rect.left(), rect.top(), rect.right(), rect.bottom())
            sheen.setColorAt(0.0, rgba(255, 255, 255, 0))
            sheen.setColorAt(0.26, rgba(255, 255, 255, int(34 + 22 * self._hover)))
            sheen.setColorAt(0.42, rgba(255, 255, 255, 0))
            sheen.setColorAt(1.0, rgba(255, 255, 255, 0))
            p.setBrush(QBrush(sheen))
            p.drawRect(rect)
        p.restore()

        # 边框
        border_color = (
            rgba(206, 242, 255, int(border_alpha))
            if self._kind in ("primary",)
            else rgba(255, 214, 196, int(border_alpha))
            if self._kind == "stop"
            else rgba(166, 220, 255, int(border_alpha))
        )
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(border_color, 1.0))
        p.drawPath(path)

        # 顶部内高光
        if enabled:
            hi = QLinearGradient(rect.left() + radius, 0, rect.right() - radius, 0)
            hi.setColorAt(0.0, rgba(255, 255, 255, 0))
            hi.setColorAt(0.5, rgba(255, 255, 255, int(95 + 30 * self._hover)))
            hi.setColorAt(1.0, rgba(255, 255, 255, 0))
            p.setPen(QPen(QBrush(hi), 1.1))
            p.drawLine(QPointF(rect.left() + radius, rect.top() + 1.6),
                       QPointF(rect.right() - radius, rect.top() + 1.6))

        # 键盘焦点
        if self.hasFocus():
            p.setPen(QPen(rgba(255, 255, 255, 150), 1.0, Qt.PenStyle.DotLine))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(rect.adjusted(2.6, 2.6, -2.6, -2.6), max(2.0, radius - 2.4), max(2.0, radius - 2.4))

        # 内容
        p.setFont(self._make_font())
        fm = QFontMetricsF(p.font())
        text = self.text()
        text_w = fm.horizontalAdvance(text)
        glyph = self._glyph if (self._glyph and self._glyph != "none") else None
        glyph_w = 16.0 if glyph else 0.0
        gap = 8.0 if glyph else 0.0
        total_w = glyph_w + gap + text_w
        x0 = rect.center().x() - total_w / 2.0
        center_y = rect.center().y() + (1.0 if pressed else 0.0)

        if glyph:
            self._draw_glyph(p, QRectF(x0, center_y - 8.0, 16.0, 16.0), glyph, alpha=255 if enabled else 95)

        if self._font_px >= 17:  # stepper 的 + / − 光靠居中即可
            text_rect = QRectF(rect.left(), center_y - rect.height() / 2, rect.width(), rect.height())
            alignment = Qt.AlignmentFlag.AlignCenter
        else:
            text_rect = QRectF(x0 + glyph_w + gap, center_y - rect.height() / 2, text_w + 2, rect.height())
            alignment = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter

        text_alpha = 250 if enabled else 105
        p.setPen(rgba(0, 24, 58, int(125 * text_alpha / 250)))
        p.drawText(text_rect.translated(0, 1.25), alignment, text)
        p.setPen(rgba(255, 255, 255, text_alpha))
        p.drawText(text_rect, alignment, text)

        p.end()

    def _draw_glyph(self, p: QPainter, r: QRectF, glyph: str, alpha: int = 255) -> None:
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        white = rgba(255, 255, 255, alpha)
        shadow = rgba(0, 24, 58, int(alpha * 0.45))
        pen = QPen(white, 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        for shift in (True, False):
            col = shadow if shift else white
            pen.setColor(col)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            dy = 1.1 if shift else 0.0
            cx = r.center().x()
            cy = r.center().y() + dy

            if glyph == "play":
                path = QPainterPath()
                path.moveTo(cx - 4.0, cy - 6.0)
                path.lineTo(cx + 6.0, cy)
                path.lineTo(cx - 4.0, cy + 6.0)
                path.closeSubpath()
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(col))
                p.drawPath(path)
            elif glyph == "stop":
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(col))
                p.drawRoundedRect(QRectF(cx - 5.0, cy - 5.0, 10.0, 10.0), 2.0, 2.0)
            elif glyph == "copy":
                p.drawRoundedRect(QRectF(cx - 5.0, cy - 6.0, 8.5, 10.0), 1.8, 1.8)
                p.drawRoundedRect(QRectF(cx - 1.5, cy - 3.0, 8.5, 10.0), 1.8, 1.8)
            elif glyph == "save":
                p.drawLine(QPointF(cx, cy - 6.0), QPointF(cx, cy + 1.0))
                p.drawLine(QPointF(cx - 3.6, cy - 2.4), QPointF(cx, cy + 1.0))
                p.drawLine(QPointF(cx + 3.6, cy - 2.4), QPointF(cx, cy + 1.0))
                p.drawLine(QPointF(cx - 6.0, cy + 3.6), QPointF(cx - 6.0, cy + 6.0))
                p.drawLine(QPointF(cx - 6.0, cy + 6.0), QPointF(cx + 6.0, cy + 6.0))
                p.drawLine(QPointF(cx + 6.0, cy + 6.0), QPointF(cx + 6.0, cy + 3.6))
        p.restore()


class CaptionButton(QPushButton):
    """Aero 标题栏按钮：最小化 / 最大化(还原) / 关闭。"""

    def __init__(self, kind: str, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.kind = kind
        self._hovered = False
        self._restore_glyph = False
        self.setFixedSize(46 if kind == "close" else 42, 28)
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

    def set_restore_glyph(self, restore: bool) -> None:
        if self._restore_glyph != restore:
            self._restore_glyph = restore
            self.update()

    def enterEvent(self, event) -> None:  # noqa: N802
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        super().mousePressEvent(event)
        self.update()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        super().mouseReleaseEvent(event)
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(1.0, 1.5, -1.0, -1.5)
        radius = 4.0
        path = QPainterPath()
        path.addRoundedRect(rect, radius, radius)
        pressed = self.isDown()

        if self.kind == "close":
            stops = (
                [(0.0, (255, 196, 176)), (0.42, (244, 106, 82)), (0.52, (219, 66, 44)), (1.0, (168, 32, 22))]
                if not pressed
                else [(0.0, (210, 82, 62)), (0.5, (178, 46, 32)), (1.0, (136, 24, 18))]
            )
            if self._hovered and not pressed:
                stops = [(0.0, (255, 222, 208)), (0.42, (255, 138, 112)), (0.52, (244, 82, 58)), (1.0, (196, 46, 32))]
            border = rgba(255, 226, 214, 185 if self._hovered else 130)
            gloss = 72 if self._hovered else 46
        else:
            alpha = 104 if (self._hovered and not pressed) else 110 if pressed else 46
            stops = [
                (0.0, (255, 255, 255, alpha)),
                (0.48, (205, 232, 255, int(alpha * 0.62))),
                (0.52, (130, 178, 228, int(alpha * 0.36))),
                (1.0, (60, 104, 154, int(alpha * 0.30))),
            ]
            border = rgba(255, 255, 255, 135 if self._hovered else 78)
            gloss = 38 if self._hovered else 18

        grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        for pos, c in stops:
            grad.setColorAt(pos, QColor(*c))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(grad))
        p.drawPath(path)

        p.save()
        p.setClipPath(path)
        top = QRectF(rect.left(), rect.top(), rect.width(), rect.height() * 0.5)
        g = QLinearGradient(top.topLeft(), top.bottomLeft())
        g.setColorAt(0.0, rgba(255, 255, 255, gloss))
        g.setColorAt(1.0, rgba(255, 255, 255, 0))
        p.setBrush(QBrush(g))
        p.drawRect(top)
        p.restore()

        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(border, 1.0))
        p.drawPath(path)

        # 符号
        cx = rect.center().x()
        cy = rect.center().y()
        glyph_col = rgba(255, 255, 255, 245)
        shadow_col = rgba(0, 20, 44, 110)

        def draw_lines(lines: list[tuple[QPointF, QPointF]], width: float = 1.6) -> None:
            for shift, col in ((True, shadow_col), (False, glyph_col)):
                dy = 1.0 if shift else 0.0
                p.setPen(QPen(col, width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                for a, b in lines:
                    p.drawLine(QPointF(a.x(), a.y() + dy), QPointF(b.x(), b.y() + dy))

        if self.kind == "min":
            draw_lines([(QPointF(cx - 5.0, cy + 3.4), QPointF(cx + 5.0, cy + 3.4))], 1.7)
        elif self.kind == "max":
            if self._restore_glyph:
                # 还原：两个错开的窗口
                draw_lines(
                    [
                        (QPointF(cx - 2.6, cy - 5.4), QPointF(cx + 5.2, cy - 5.4)),
                        (QPointF(cx + 5.2, cy - 5.4), QPointF(cx + 5.2, cy + 2.0)),
                        (QPointF(cx - 4.8, cy - 2.8), QPointF(cx + 2.8, cy - 2.8)),
                        (QPointF(cx + 2.8, cy - 2.8), QPointF(cx + 2.8, cy + 4.6)),
                        (QPointF(cx + 2.8, cy + 4.6), QPointF(cx - 4.8, cy + 4.6)),
                        (QPointF(cx - 4.8, cy + 4.6), QPointF(cx - 4.8, cy - 2.8)),
                    ],
                    1.5,
                )
            else:
                r = QRectF(cx - 5.2, cy - 4.4, 10.4, 9.0)
                draw_lines(
                    [
                        (QPointF(r.left(), r.top()), QPointF(r.right(), r.top())),
                        (QPointF(r.right(), r.top()), QPointF(r.right(), r.bottom())),
                        (QPointF(r.right(), r.bottom()), QPointF(r.left(), r.bottom())),
                        (QPointF(r.left(), r.bottom()), QPointF(r.left(), r.top())),
                    ],
                    1.5,
                )
                # 顶部更粗的边，模拟 Aero 窗口图标
                if pressed:
                    p.setPen(QPen(rgba(255, 255, 255, 100), 1.0))
            p.setBrush(Qt.BrushStyle.NoBrush)
        else:  # close
            draw_lines(
                [
                    (QPointF(cx - 4.8, cy - 4.8), QPointF(cx + 4.8, cy + 4.8)),
                    (QPointF(cx + 4.8, cy - 4.8), QPointF(cx - 4.8, cy + 4.8)),
                ],
                1.7,
            )
        p.end()


class AeroProgressBar(QWidget):
    """带流光动画与缓动跟随的 Aero 进度条。"""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(8)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._value = 0.0
        self._target = 0.0
        self._busy = False
        self._phase = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(30)
        self._timer.timeout.connect(self._tick)

    def set_value(self, value: float) -> None:
        self._target = max(0.0, min(100.0, float(value)))
        self._ensure_timer()

    def set_busy(self, busy: bool) -> None:
        self._busy = busy
        self._ensure_timer()

    def reset(self) -> None:
        self._target = 0.0
        self._busy = False
        self._ensure_timer()

    def begin(self) -> None:
        """开始一次新的计算：直接清零并启动流光，避免从 100% 倒滑。"""
        self._value = 0.0
        self._target = 0.0
        self._phase = 0.0
        self._busy = True
        self._ensure_timer()
        self.update()

    def clear(self) -> None:
        """立即清空进度（取消或失败时使用）。"""
        self._value = 0.0
        self._target = 0.0
        self._busy = False
        self._timer.stop()
        self.update()

    def _ensure_timer(self) -> None:
        if not self._timer.isActive():
            self._timer.start()

    def _tick(self) -> None:
        diff = self._target - self._value
        if abs(diff) < 0.12:
            self._value = self._target
        else:
            self._value += diff * 0.24
        self._phase = (self._phase + 0.022) % 1.0
        self.update()
        if not self._busy and abs(self._target - self._value) < 0.12:
            self._value = self._target
            self._timer.stop()

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        track = QRectF(0.5, 1.0, self.width() - 1.0, self.height() - 2.0)
        radius = track.height() / 2.0

        p.setPen(QPen(rgba(120, 190, 250, 42), 1.0))
        p.setBrush(QBrush(rgba(2, 12, 25, 190)))
        p.drawRoundedRect(track, radius, radius)

        fraction = self._value / 100.0
        if self._busy and fraction < 0.012:
            # 刚启动时的不定进度滑块
            seg_w = track.width() * 0.16
            x = -seg_w + (track.width() + seg_w) * ((self._phase * 1.6) % 1.0)
            fill = QRectF(max(track.left(), x), track.top(), seg_w, track.height())
        else:
            fill_w = track.width() * fraction
            if fill_w <= 0.5:
                p.end()
                return
            fill = QRectF(track.left(), track.top(), max(fill_w, track.height()), track.height())

        clip = QPainterPath()
        clip.addRoundedRect(track, radius, radius)
        p.save()
        p.setClipPath(clip)

        grad = QLinearGradient(track.left(), 0, track.right(), 0)
        grad.setColorAt(0.0, QColor("#1a86e6"))
        grad.setColorAt(0.45, QColor("#37b5ff"))
        grad.setColorAt(1.0, QColor("#93edff"))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(grad))
        p.drawRoundedRect(fill, radius, radius)

        # 顶部高光
        p.setBrush(QBrush(rgba(255, 255, 255, 72)))
        p.drawRoundedRect(QRectF(fill.left() + 2, fill.top() + 0.8, max(0.0, fill.width() - 4), fill.height() * 0.42), radius * 0.6, radius * 0.6)

        # 流光
        if self._busy:
            band_w = max(46.0, track.width() * 0.10)
            x = -band_w + (track.width() + band_w * 2) * self._phase
            band = QLinearGradient(x, 0, x + band_w, 0)
            band.setColorAt(0.0, rgba(255, 255, 255, 0))
            band.setColorAt(0.5, rgba(255, 255, 255, 150))
            band.setColorAt(1.0, rgba(255, 255, 255, 0))
            p.setBrush(QBrush(band))
            p.drawRect(QRectF(x, fill.top(), band_w, fill.height()))
        p.restore()
        p.end()


class GlassCard(QFrame):
    """半透明玻璃卡片，用于控制区和结果区。"""

    def __init__(self, variant: str = "control", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.variant = variant
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        radius = 11.0
        path = QPainterPath()
        path.addRoundedRect(r, radius, radius)

        if self.variant == "control":
            c_top, c_bottom = rgba(82, 150, 216, 70), rgba(14, 44, 82, 110)
            border = rgba(168, 224, 255, 88)
        else:
            c_top, c_bottom = rgba(22, 60, 104, 130), rgba(4, 15, 31, 142)
            border = rgba(156, 214, 255, 62)

        grad = QLinearGradient(r.topLeft(), r.bottomLeft())
        grad.setColorAt(0.0, c_top)
        grad.setColorAt(0.45, QColor((c_top.red() + c_bottom.red()) // 2, (c_top.green() + c_bottom.green()) // 2, (c_top.blue() + c_bottom.blue()) // 2, (c_top.alpha() + c_bottom.alpha()) // 2))
        grad.setColorAt(1.0, c_bottom)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(grad))
        p.drawPath(path)

        # 顶部斜向玻璃反光
        p.save()
        p.setClipPath(path)
        sheen = QLinearGradient(r.left(), r.top(), r.left() + r.width() * 0.7, r.top() + r.height() * 0.9)
        sheen.setColorAt(0.0, rgba(255, 255, 255, 22 if self.variant == "control" else 12))
        sheen.setColorAt(0.45, rgba(255, 255, 255, 5))
        sheen.setColorAt(1.0, rgba(255, 255, 255, 0))
        p.setBrush(QBrush(sheen))
        p.drawRect(r)
        p.restore()

        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(border, 1.0))
        p.drawPath(path)

        line_grad = QLinearGradient(r.left() + radius, 0, r.right() - radius, 0)
        line_grad.setColorAt(0.0, rgba(255, 255, 255, 0))
        line_grad.setColorAt(0.35, rgba(255, 255, 255, 78))
        line_grad.setColorAt(0.7, rgba(255, 255, 255, 28))
        line_grad.setColorAt(1.0, rgba(255, 255, 255, 0))
        p.setPen(QPen(QBrush(line_grad), 1.0))
        p.drawLine(QPointF(r.left() + radius, r.top() + 1.4), QPointF(r.right() - radius, r.top() + 1.4))
        p.end()
