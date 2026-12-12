"""Q-format fixed-point arithmetic.

``QFormat(frac_bits, total_bits)`` describes a signed fixed-point number: the
integer ``raw`` value represents ``raw / 2**frac_bits`` and must fit in
``total_bits`` bits. Q15 is ``QFormat(15, 16)``, Q1.15 is the same thing, and
Q8.8 is ``QFormat(8, 16)``.

Two conventions are fixed here on purpose:

* rounding is half away from zero, not Python's banker's rounding, because that
  is what the usual C implementation of ``(x + half) >> shift`` does and it keeps
  the Python reference and a firmware port in agreement;
* every operation saturates instead of wrapping. A wrap in an audio or control
  path turns a small overshoot into a full-scale sign flip, which is much worse
  than clipping.
"""

from __future__ import annotations

from dataclasses import dataclass


def shift_round(value: int, shift: int) -> int:
    """``value >> shift`` with half-away-from-zero rounding."""
    if shift < 0:
        raise ValueError("shift must be >= 0")
    if shift == 0:
        return int(value)
    half = 1 << (shift - 1)
    if value >= 0:
        return (int(value) + half) >> shift
    return -((-int(value) + half) >> shift)


def div_round(numerator: int, denominator: int) -> int:
    """Integer division with half-away-from-zero rounding."""
    denominator = int(denominator)
    if denominator == 0:
        raise ZeroDivisionError("fixed-point division by zero")
    numerator = int(numerator)
    negative = (numerator < 0) != (denominator < 0)
    top = abs(numerator)
    bottom = abs(denominator)
    quotient = (2 * top + bottom) // (2 * bottom)
    return -quotient if negative else quotient


@dataclass(frozen=True)
class QFormat:
    """A signed fixed-point format."""

    frac_bits: int
    total_bits: int = 32

    def __post_init__(self) -> None:
        if self.total_bits < 2:
            raise ValueError("total_bits must be >= 2")
        if not 1 <= self.frac_bits < self.total_bits:
            raise ValueError(
                "frac_bits must be >= 1 and less than total_bits (%d)" % self.total_bits
            )

    # -- description -------------------------------------------------------

    @property
    def scale(self) -> int:
        return 1 << self.frac_bits

    @property
    def resolution(self) -> float:
        return 1.0 / self.scale

    @property
    def max_raw(self) -> int:
        return (1 << (self.total_bits - 1)) - 1

    @property
    def min_raw(self) -> int:
        return -(1 << (self.total_bits - 1))

    @property
    def max_value(self) -> float:
        return self.max_raw / self.scale

    @property
    def min_value(self) -> float:
        return self.min_raw / self.scale

    def __str__(self) -> str:
        return "Q%d.%d" % (self.total_bits - self.frac_bits, self.frac_bits)

    # -- conversion --------------------------------------------------------

    def saturate(self, raw: int) -> int:
        """Clamp a raw value into the representable range."""
        raw = int(raw)
        if raw > self.max_raw:
            return self.max_raw
        if raw < self.min_raw:
            return self.min_raw
        return raw

    def from_float(self, value: float) -> int:
        """Convert a real number to a raw value, rounding and saturating."""
        if value != value:  # NaN
            raise ValueError("cannot convert NaN to fixed point")
        if value == float("inf"):
            return self.max_raw
        if value == float("-inf"):
            return self.min_raw
        scaled = float(value) * self.scale
        if scaled >= 0:
            raw = int(scaled + 0.5)
        else:
            raw = -int(-scaled + 0.5)
        return self.saturate(raw)

    def to_float(self, raw: int) -> float:
        return int(raw) / self.scale

    def to_format(self, raw: int, target: "QFormat") -> int:
        """Rescale a raw value from this format to another."""
        if not isinstance(target, QFormat):
            raise TypeError("target must be a QFormat")
        if target.frac_bits >= self.frac_bits:
            return target.saturate(int(raw) << (target.frac_bits - self.frac_bits))
        return target.saturate(shift_round(int(raw), self.frac_bits - target.frac_bits))

    # -- arithmetic --------------------------------------------------------

    def add(self, a: int, b: int) -> int:
        return self.saturate(int(a) + int(b))

    def sub(self, a: int, b: int) -> int:
        return self.saturate(int(a) - int(b))

    def mul(self, a: int, b: int) -> int:
        """Multiply two raw values of this format, keeping this format."""
        return self.saturate(shift_round(int(a) * int(b), self.frac_bits))

    def div(self, a: int, b: int) -> int:
        """Divide two raw values of this format, keeping this format."""
        return self.saturate(div_round(int(a) << self.frac_bits, int(b)))

    def mul_wide(self, a: int, b: int) -> int:
        """Unshifted product, for callers that accumulate before rescaling."""
        return int(a) * int(b)
