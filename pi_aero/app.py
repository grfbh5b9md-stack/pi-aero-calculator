"""应用入口：创建 QApplication、应用 Aero 样式并显示主窗口。"""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication

from .main_window import APP_NAME, APP_VERSION, AeroPiWindow
from .theme import apply_app_style

_KNOWN_PREFIX_100 = (
    "3.14159265358979323846264338327950288419716939937510"
    "58209749445923078164062862089986280348253421170679"
)


def _run_self_test(app: QApplication, window: AeroPiWindow, shot_path: Path | None, digits: int) -> None:
    """--self-test [截图路径] [位数]：等待计算完成、校验结果、可选截图后自动退出。"""
    state = {"phase": "wait", "ticks": 0}

    if digits != 10_000:
        # 自检指定了其他位数：取消默认的 10,000 位自动计算，改用自定义位数
        window._auto_timer.stop()
        window.digits_input.setText(str(digits))
        window.start_calculation()

    def fail(message: str) -> None:
        print(f"SELFTEST FAILED: {message}", flush=True)
        app.exit(2)

    def cleanup() -> None:
        timer.stop()
        window.close()

    def poll() -> None:
        state["ticks"] += 1
        if state["phase"] == "wait":
            if (
                window._worker is None
                and not window._computing
                and window._result_digits == digits
                and len(window._raw_value) == digits + 2
            ):
                state["phase"] = "settle"
                state["ticks"] = 0
            elif state["ticks"] > 800:  # 约 40 秒
                detail = (
                    f"computing={window._computing} worker={window._worker is not None} "
                    f"digits={window._result_digits} raw_len={len(window._raw_value)} "
                    f"visible={window.isVisible()} status={window.status_label.text()!r} "
                    f"progress={window.progress._value:.1f} pending={window._pending_digits}"
                )
                cleanup()
                fail(f"等待计算超时 ({detail})")
            return
        if state["ticks"] < 10:  # 再停留 0.5 秒，让进度条与界面动画收尾
            return
        raw = window._raw_value
        ok = (
            window._result_digits == digits
            and len(raw) == digits + 2
            and raw.startswith(_KNOWN_PREFIX_100)
            and window.start_btn.isEnabled()
            and window.copy_btn.isEnabled()
        )
        if shot_path is not None:
            try:
                if not shot_path.parent.exists():
                    shot_path.parent.mkdir(parents=True, exist_ok=True)
                window.grab().save(str(shot_path))
            except OSError as exc:
                cleanup()
                fail(f"截图写入失败: {exc}")
                return
        timer.stop()
        if ok:
            print(
                f"SELFTEST OK digits={window._result_digits} raw_len={len(raw)} "
                f"elapsed={window.stat_time._value.text()} speed={window.stat_speed._value.text()}",
                flush=True,
            )
            window.close()
            app.exit(0)
        else:
            cleanup()
            fail(f"结果校验失败 digits={window._result_digits} raw_len={len(raw)}")

    timer = QTimer(window)
    timer.setInterval(50)
    timer.timeout.connect(poll)
    timer.start()


def _set_windows_app_id() -> None:
    """让 Windows 任务栏使用本应用的图标，而不是 python.exe 的图标。"""
    if sys.platform != "win32":
        return
    try:  # pragma: no cover - 仅在 Windows 上执行
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "AeroPiLab.PiAeroCalculator.1"
        )
    except Exception:
        pass


def main() -> int:
    _set_windows_app_id()
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("PiAeroCalculator")
    app.setApplicationDisplayName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName("Aero Pi Lab")
    app.setDesktopFileName("local.piaero.calculator")
    apply_app_style(app)

    window = AeroPiWindow()
    window.show()
    window.raise_()
    window.activateWindow()

    argv = sys.argv[1:]
    if "--self-test" in argv:
        index = argv.index("--self-test")
        extras = argv[index + 1 :]
        shot: Path | None = None
        digits = 10_000
        if extras and extras[0] != "-":
            shot = Path(extras[0]).expanduser().resolve()
        if len(extras) > 1:
            try:
                digits = int(extras[1])
            except ValueError:
                print(f"SELFTEST FAILED: 非法位数 {extras[1]!r}", flush=True)
                window.close()
                return 2
            if digits < 1 or digits > 1_000_000:
                print(f"SELFTEST FAILED: 位数超出范围 {digits}", flush=True)
                window.close()
                return 2
        _run_self_test(app, window, shot, digits)

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
