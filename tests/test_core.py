"""计算内核单元测试：python -m unittest discover -s tests -v"""

from __future__ import annotations

import importlib.util
import threading
import time
import unittest

from pi_aero.core import (
    GUARD_DIGITS,
    MAX_DECIMAL_PLACES,
    CalculationCancelled,
    PiCalculationError,
    compute_pi,
    format_pi_display,
    validate_decimal_places,
)

KNOWN_100 = (
    "3."
    "14159265358979323846264338327950288419716939937510"
    "58209749445923078164062862089986280348253421170679"
)
KNOWN_200 = KNOWN_100 + (
    "82148086513282306647093844609550582231725359408128"
    "48111745028410270193852110555964462294895493038196"
)


class ComputePiTests(unittest.TestCase):
    def test_known_digits(self) -> None:
        self.assertEqual(compute_pi(1).value, "3.1")
        self.assertEqual(compute_pi(50).value, KNOWN_100[:52])
        self.assertEqual(compute_pi(100).value, KNOWN_100)
        self.assertEqual(compute_pi(200).value, KNOWN_200)

    def test_lengths_and_guard_digits(self) -> None:
        for places in (1, 9, 10, 80, 81, 1000, 10_000):
            with self.subTest(places=places):
                result = compute_pi(places)
                self.assertEqual(len(result.value), places + 2)
                self.assertEqual(result.value[1], ".")
                self.assertEqual(result.value[0], "3")
                self.assertTrue(result.value[2:].isdigit())
                self.assertEqual(result.terms, (places + GUARD_DIGITS) // 14 + 2)
                self.assertGreater(result.elapsed_seconds, 0)
                self.assertGreater(result.digits_per_second, 0)

    @unittest.skipUnless(importlib.util.find_spec("mpmath"), "需要安装 mpmath 才能做独立交叉校验")
    def test_matches_mpmath_at_10000_digits(self) -> None:
        from mpmath import mp

        mp.dps = 10_050
        reference = str(mp.pi).split(".")[1][:10_000]
        result = compute_pi(10_000)
        self.assertEqual(result.value.split(".")[1], reference)

    def test_display_grouping(self) -> None:
        result = compute_pi(100)
        lines = result.display.split("\n")
        self.assertTrue(lines[0].startswith("3.1415926535 8979323846 "))
        self.assertEqual(len(lines[0].split(".")[1].split(" ")), 8)
        self.assertEqual(lines[1].split(" "), ["8628034825", "3421170679"])
        self.assertEqual(len(lines), 2)
        self.assertEqual(result.display.replace(" ", "").replace("\n", ""), result.value)

    def test_display_partial_line(self) -> None:
        self.assertEqual(format_pi_display("3.141592653589793"), "3.1415926535 89793")
        self.assertEqual(format_pi_display("3.14"), "3.14")
        self.assertEqual(format_pi_display("3."), "3.")

    def test_invalid_places(self) -> None:
        for bad in (0, -1, MAX_DECIMAL_PLACES + 1, "abc", None, True, 1.5):
            with self.subTest(bad=bad):
                with self.assertRaises(PiCalculationError):
                    compute_pi(bad)  # type: ignore[arg-type]
        self.assertEqual(validate_decimal_places(MAX_DECIMAL_PLACES), MAX_DECIMAL_PLACES)
        self.assertEqual(validate_decimal_places("100"), 100)

    def test_progress_is_monotonic_and_complete(self) -> None:
        seen: list[float] = []
        result = compute_pi(20_000, progress=seen.append)
        self.assertEqual(seen[0], 0.0)
        self.assertEqual(seen[-1], 1.0)
        self.assertEqual(seen, sorted(seen))
        self.assertGreater(len(seen), 20)
        self.assertEqual(result.decimal_places, 20_000)

    def test_cancel_before_start(self) -> None:
        event = threading.Event()
        event.set()
        with self.assertRaises(CalculationCancelled):
            compute_pi(100, cancel_event=event)

    def test_cancel_mid_run(self) -> None:
        event = threading.Event()
        seen: list[float] = []

        def on_progress(fraction: float) -> None:
            seen.append(fraction)
            if fraction > 0.15:
                event.set()

        started = time.perf_counter()
        with self.assertRaises(CalculationCancelled):
            compute_pi(400_000, cancel_event=event, progress=on_progress)
        elapsed = time.perf_counter() - started
        self.assertLess(seen[-1], 0.5)
        self.assertLess(elapsed, 3.0)


if __name__ == "__main__":
    unittest.main()
