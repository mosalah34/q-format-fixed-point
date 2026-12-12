"""Q-format fixed-point conversion and saturating arithmetic.

A value is stored as an integer ``raw`` that means ``raw / 2**frac_bits``. Every
operation here is integer arithmetic with explicit rounding and saturation, so
the same sequence can be written in C on a target without a floating point unit.
"""

from .q import QFormat, div_round, shift_round

__all__ = ["QFormat", "shift_round", "div_round"]

__version__ = "0.1.0"
