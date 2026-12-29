"""圆周率计算内核：Chudnovsky 级数 + 整数二分拆分（纯 Python，只用 CPU）。

不依赖 decimal / mpmath 等浮点库，全部用整数运算得到精确的小数位。
"""

from __future__ import annotations

import math
import sys
import threading
import time
from dataclasses import dataclass
from typing import Callable, Optional

# Python 3.11+ 默认限制超大整数转字符串的位数，这里放开，才能输出百万位结果。
try:  # pragma: no cover - 仅取决于解释器版本
    sys.set_int_max_str_digits(0)
except AttributeError:  # pragma: no cover
    pass

MIN_DECIMAL_PLACES = 1
MAX_DECIMAL_PLACES = 1_000_000
# 多算的保护位，保证截断到目标位数时不会因舍入/截断产生末位误差。
GUARD_DIGITS = 24
# 640320^3 / 24，Chudnovsky 级数的标准常数。
_C3_OVER_24 = 640320**3 // 24
_SQRT_10005 = 10005
_TERMS_DIGITS = 14  # 每一项约贡献 14.18 位，用 14 做保守估计并额外加项

ProgressCallback = Callable[[float], None]


class PiCalculationError(ValueError):
    """输入不合法时抛出。"""


class CalculationCancelled(Exception):
    """计算被用户取消。"""


@dataclass(frozen=True)
class PiResult:
    """一次计算的完整结果。"""

    decimal_places: int
    value: str  # 连续数字，例如 "3.1415926535..."
    display: str  # 每 10 位分组、每行 80 位的展示文本
    elapsed_seconds: float  # 总耗时（含格式化）
    terms: int  # 使用的级数项数
    working_digits: int  # 参与整数运算的小数位数（含保护位）
    guard_digits: int = GUARD_DIGITS

    @property
    def digits_per_second(self) -> float:
        return self.decimal_places / self.elapsed_seconds if self.elapsed_seconds > 0 else 0.0


def validate_decimal_places(decimal_places: int) -> int:
    """校验小数位数，返回 int；非法输入抛出 PiCalculationError。"""
    if isinstance(decimal_places, bool):
        raise PiCalculationError("小数位数必须是整数")
    if isinstance(decimal_places, int):
        value = decimal_places
    elif isinstance(decimal_places, str):
        try:
            value = int(decimal_places.strip(), 10)
        except ValueError as exc:
            raise PiCalculationError("小数位数必须是整数") from exc
    else:
        raise PiCalculationError("小数位数必须是整数")
    if value < MIN_DECIMAL_PLACES or value > MAX_DECIMAL_PLACES:
        raise PiCalculationError(
            f"小数位数需在 {MIN_DECIMAL_PLACES:,} – {MAX_DECIMAL_PLACES:,} 之间"
        )
    return value


def format_pi_display(
    value: str, group_size: int = 10, groups_per_line: int = 8
) -> str:
    """把连续数字排版成便于阅读的分组文本（只影响展示，不影响复制/保存的原始值）。"""
    whole, dot, frac = value.partition(".")
    if not dot:
        return value
    groups = [frac[i : i + group_size] for i in range(0, len(frac), group_size)]
    if not groups:
        return whole + "."
    lines: list[str] = []
    for line_start in range(0, len(groups), groups_per_line):
        chunk = " ".join(groups[line_start : line_start + groups_per_line])
        if line_start == 0:
            chunk = f"{whole}.{chunk}"
        lines.append(chunk)
    return "\n".join(lines)


def compute_pi(
    decimal_places: int,
    *,
    cancel_event: Optional[threading.Event] = None,
    progress: Optional[ProgressCallback] = None,
) -> PiResult:
    """计算圆周率小数点后 ``decimal_places`` 位。

    算法：Chudnovsky 公式配合整数二分拆分（binary splitting）。

        π = 426880 * sqrt(10005) / Σ (-1)^k (6k)! (13591409 + 545140134k)
                                      / ((3k)! (k!)^3 (640320)^(3k))

    ``cancel_event`` 可在任意时刻置位以中断计算，中断时抛出 CalculationCancelled。
    ``progress`` 接收 0.0–1.0 的进度值。
    """
    places = validate_decimal_places(decimal_places)
    started = time.perf_counter()

    def report(fraction: float) -> None:
        if progress is not None:
            progress(max(0.0, min(1.0, fraction)))

    def check_cancel() -> None:
        if cancel_event is not None and cancel_event.is_set():
            raise CalculationCancelled()

    check_cancel()
    report(0.0)

    working = places + GUARD_DIGITS
    terms = working // _TERMS_DIGITS + 2
    report_every = max(1, terms // 160)

    def binary_split(a: int, b: int) -> tuple[int, int, int]:
        if b - a == 1:
            check_cancel()
            if a == 0:
                p = q = 1
            else:
                p = (6 * a - 5) * (2 * a - 1) * (6 * a - 1)
                q = a * a * a * _C3_OVER_24
            t = p * (13591409 + 545140134 * a)
            if a & 1:
                t = -t
            done = a + 1
            if done % report_every == 0 or done == terms:
                report(0.92 * done / terms)
            return p, q, t

        mid = (a + b) // 2
        p1, q1, t1 = binary_split(a, mid)
        p2, q2, t2 = binary_split(mid, b)
        return p1 * p2, q1 * q2, t1 * q2 + p1 * t2

    _p, q, t = binary_split(0, terms)
    check_cancel()
    report(0.94)

    # 整数开平方：isqrt(10005 * 10^(2*working)) ≈ sqrt(10005) * 10^working
    one = 10**working
    sqrt_c = math.isqrt(_SQRT_10005 * one * one)
    report(0.962)

    pi_scaled = (q * 426880 * sqrt_c) // t  # π * 10^working（已截断到整数）
    check_cancel()
    report(0.972)

    digits = str(pi_scaled)
    check_cancel()

    # digits 形如 "3141592653..."，取整数位 + 目标小数位，剩余保护位直接舍弃。
    needed = places + 1
    if len(digits) < needed:  # 理论上不会发生，做一下兜底
        raise PiCalculationError("内部精度不足，无法生成结果")
    digits = digits[:needed]
    value = digits[0] + "." + digits[1:]
    report(0.985)

    display = format_pi_display(value)
    report(1.0)

    return PiResult(
        decimal_places=places,
        value=value,
        display=display,
        elapsed_seconds=time.perf_counter() - started,
        terms=terms,
        working_digits=working,
    )


if __name__ == "__main__":  # 命令行快速体验：python -m pi_aero.core 1000
    import argparse

    parser = argparse.ArgumentParser(description="计算圆周率到指定小数位")
    parser.add_argument("places", nargs="?", type=int, default=100, help="小数位数")
    parser.add_argument("--raw", action="store_true", help="输出连续数字而不是分组文本")
    args = parser.parse_args()
    result = compute_pi(args.places)
    print(result.value if args.raw else result.display)
    print(f"\n[完成] {result.decimal_places:,} 位小数 · {result.elapsed_seconds:.3f} 秒")
