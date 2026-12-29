"""开发期界面冒烟测试：真实启动窗口，自动点击按钮并保存截图。

用法：.venv/bin/python scripts/ui_probe.py [--full]
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QEventLoop  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from pi_aero.core import compute_pi  # noqa: E402
from pi_aero.main_window import AeroPiWindow  # noqa: E402
from pi_aero.theme import apply_app_style  # noqa: E402

SHOTS = ROOT / "screenshots"
FULL = "--full" in sys.argv


def pump(app: QApplication, ms: int = 60) -> None:
    app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, ms)


def wait_for(app: QApplication, condition, timeout: float = 20.0, desc: str = "") -> None:
    end = time.monotonic() + timeout
    while not condition():
        if time.monotonic() > end:
            raise TimeoutError(f"等待超时: {desc}")
        pump(app, 30)
        time.sleep(0.006)


def shot(win: AeroPiWindow, name: str, settle: float = 0.35) -> None:
    end = time.monotonic() + settle
    while time.monotonic() < end:
        QApplication.processEvents()
        time.sleep(0.015)
    win.grab().save(str(SHOTS / name))


def main() -> int:
    app = QApplication(sys.argv[:1])
    apply_app_style(app)
    win = AeroPiWindow()
    win.show()

    # 1) 自动计算默认 10,000 位
    wait_for(app, lambda: (not win._computing) and bool(win._raw_value), 10, "默认 10,000 位")
    ref = compute_pi(10_000)
    assert win._raw_value == ref.value, "默认结果与内核不一致"
    assert win._result_digits == 10_000
    assert win.copy_btn.isEnabled() and win.save_btn.isEnabled()
    assert "计算完成" in win.status_label.text()
    shot(win, "ui_default.png")
    print("[1] 默认 10,000 位计算完成:", win.stat_time._value.text(), win.stat_speed._value.text())

    # 2) 预设 100,000 位
    chip_100k = next(b for v, b in win._preset_buttons if v == 100_000)
    chip_100k.click()
    wait_for(app, lambda: (not win._computing) and win._result_digits == 100_000, 15, "100,000 位")
    ref_100k = compute_pi(100_000)
    assert win._raw_value == ref_100k.value
    assert chip_100k.isChecked()
    assert win.result_text.toPlainText().startswith("3.1415926535 8979323846")
    shot(win, "ui_100k.png")
    print("[2] 100,000 位计算完成:", win.stat_time._value.text(), win.stat_speed._value.text())

    # 3) 复制按钮：剪贴板应为连续数字
    win.copy_btn.click()
    pump(app)
    clip = QApplication.clipboard().text()
    assert clip == win._raw_value, f"剪贴板内容不一致: len={len(clip)}"
    assert win.copy_btn.text() == "已复制"
    QApplication.clipboard().clear()
    print("[3] 复制结果正确: 连续", len(clip), "字符")

    # 4) 自定义输入 + Enter
    win.digits_input.setEnabled(True)
    win.digits_input.setText("12345")
    win.digits_input.returnPressed.emit()
    wait_for(app, lambda: (not win._computing) and win._result_digits == 12345, 10, "自定义 12,345 位")
    assert all(not b.isChecked() for _v, b in win._preset_buttons), "自定义位数不应选中预设"
    assert win._raw_value.startswith("3.14159265358979323846264338327950288419716939937510")
    assert len(win._raw_value) == 12345 + 2
    assert win.digits_input.text() == "12345"
    print("[4] 自定义 12,345 位计算完成:", win.stat_time._value.text())

    # 4b) 保存 TXT（替换文件对话框，验证真实写盘内容）
    import pi_aero.main_window as mw

    saved_path = ROOT / "build" / "ui_probe_saved_pi.txt"
    original_dialog = mw.QFileDialog.getSaveFileName
    mw.QFileDialog.getSaveFileName = staticmethod(
        lambda *args, **kwargs: (str(saved_path), "文本文件 (*.txt)")
    )
    try:
        win.save_btn.click()
        pump(app, 80)
    finally:
        mw.QFileDialog.getSaveFileName = original_dialog
    saved_text = saved_path.read_text(encoding="utf-8")
    assert saved_text == win._raw_value + "\n", "保存文件内容不匹配"
    assert saved_path.name in win.status_label.text(), win.status_label.text()
    print("[4b] 保存 TXT 正确: 连续数字 + 换行，共", len(saved_text), "字符")

    # 5) 非法输入
    win.digits_input.setText("0")
    win.start_calculation()
    pump(app)
    assert not win._computing and win._worker is None
    assert "请输入" in win.status_label.text(), win.status_label.text()
    print("[5] 非法输入提示:", win.status_label.text())

    # 5b) 步进按钮（+ / −）与预设高亮联动
    win.digits_input.setText("1234")
    win.plus_btn.click()
    pump(app)
    assert win.digits_input.text() == "1334", win.digits_input.text()
    assert all(not b.isChecked() for _v, b in win._preset_buttons)
    win.minus_btn.click()
    pump(app)
    assert win.digits_input.text() == "1234", win.digits_input.text()
    print("[5b] 步进按钮正常: 1234 → 1334 → 1234")

    # 6) 最小尺寸布局截图
    win.resize(980, 680)
    pump(app, 100)
    time.sleep(0.15)
    shot(win, "ui_min_size.png", settle=0.1)
    print("[6] 最小尺寸截图完成:", win.width(), "x", win.height())
    win.resize(1120, 749)
    pump(app, 100)
    time.sleep(0.15)

    # 7) 开始百万位计算并中途取消
    win.digits_input.setText("1000000")
    win.start_calculation()
    wait_for(app, lambda: win._computing and win.progress._value > 1.5, 5, "百万位进度")
    pump(app)
    shot(win, "ui_running.png", settle=0.05)
    win.stop_calculation()
    wait_for(app, lambda: not win._computing, 8, "取消计算")
    assert win.status_label.text() == "已取消计算", win.status_label.text()
    assert win._result_digits == 12345 and len(win._raw_value) == 12347, "取消后应保留旧结果"
    assert win.copy_btn.isEnabled() and win.start_btn.isEnabled()
    print("[7] 中途取消成功，旧结果保留:", win.status_label.text(), "|", win.status_right.text())

    # 8) 最大化 / 还原
    win.toggle_maximize()
    pump(app, 150)
    time.sleep(0.2)
    assert win.isMaximized(), "窗口未最大化"
    shot(win, "ui_maximized.png", settle=0.1)
    win.toggle_maximize()
    pump(app, 150)
    time.sleep(0.2)
    assert not win.isMaximized(), "窗口未还原"
    print("[8] 最大化/还原正常:", win.width(), "x", win.height())

    if FULL:
        # 9) 完整计算 1,000,000 位
        win.digits_input.setText("1000000")
        win.start_calculation()
        wait_for(app, lambda: (not win._computing) and win._result_digits == 1_000_000, 90, "1,000,000 位")
        r = win._raw_value
        assert len(r) == 1_000_002 and r.startswith("3.141592653589793238462643383279")
        assert "1,000,000" in win.stat_digits._value.text()
        shot(win, "ui_1m.png", settle=0.6)
        print("[9] 1,000,000 位计算完成:", win.stat_time._value.text(), win.stat_speed._value.text())
        print("    head:", r[:62])
        print("    tail:", r[-40:])

    win.close()
    pump(app, 100)
    print("ALL UI CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
