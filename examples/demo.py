"""Show conversions, saturation and a fixed-point filter next to the float one.

Everything is integer arithmetic with explicit rounding; the float column exists
only so the error is visible.

Run with:  python examples/demo.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from qformat import QFormat

Q15 = QFormat(15, 16)
Q8_8 = QFormat(8, 16)
Q31 = QFormat(31, 32)


def main():
    print("Formats")
    print("  format   raw range                     resolution   value range")
    for fmt in (Q15, Q8_8, Q31):
        print(
            "  %-7s  %11d .. %-11d  %.3e   %+.6f .. %+.6f"
            % (
                str(fmt),
                fmt.min_raw,
                fmt.max_raw,
                fmt.resolution,
                fmt.min_value,
                fmt.max_value,
            )
        )
    print()

    print("Q1.15 conversion")
    print("     value      raw   back        error (LSB)")
    for value in (0.0, 0.25, 0.5, 0.999, -0.5, -1.0):
        raw = Q15.from_float(value)
        back = Q15.to_float(raw)
        error_lsb = (raw - value * Q15.scale)
        print("  %+9.5f  %6d   %+9.6f   %+0.3f" % (value, raw, back, error_lsb))
    print()

    print("Saturation instead of wrap")
    a = Q15.from_float(0.9)
    total = Q15.add(a, a)
    print("  0.9 + 0.9 in Q1.15")
    print("    raw: %d + %d = %d" % (a, a, total))
    print("    as float: %.5f (the true sum is 1.8)" % Q15.to_float(total))
    print("    wrapping would have produced a large negative number instead")
    print()

    print("First-order low pass, k = 0.25, step input 0 -> 0.5")
    k_float = 0.25
    y_float = 0.0
    y_fixed = Q15.from_float(0.0)
    k_fixed = Q15.from_float(k_float)
    step_input = Q15.from_float(0.5)
    print("  sample  float      fixed raw  fixed value  error (LSB)")
    for sample in range(1, 9):
        y_float += (0.5 - y_float) * k_float
        y_fixed = Q15.add(y_fixed, Q15.mul(Q15.sub(step_input, y_fixed), k_fixed))
        error_lsb = y_fixed - y_float * Q15.scale
        print(
            "  %6d  %.6f   %9d  %+.6f     %+0.2f"
            % (sample, y_float, y_fixed, Q15.to_float(y_fixed), error_lsb)
        )
    print()

    print("Multiplication rounding, Q8.8")
    one_lsb = Q8_8.from_float(1.0 / 256)
    half = Q8_8.from_float(0.5)
    product = Q8_8.mul(one_lsb, half)
    print("  (1/256) * 0.5 = 0.001953125, one half step in Q8.8")
    print("  raw %d * raw %d -> raw %d (rounded away from zero)" % (one_lsb, half, product))


if __name__ == "__main__":
    main()
