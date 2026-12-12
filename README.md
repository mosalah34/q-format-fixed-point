# q-format-fixed-point

Q-format fixed-point conversion and saturating arithmetic, in pure Python.

A fixed-point number is an integer that means something else: `raw / 2**frac_bits`.
That is the whole idea, and it is easy to get subtly wrong, because the rounding
rule and the overflow rule decide whether a firmware port and its Python
reference agree. This package pins both: rounding is half away from zero, and
every operation saturates instead of wrapping.

No dependencies, Python 3.8+.

## What is in the box

| Module | Purpose |
| --- | --- |
| `qformat/q.py` | `QFormat` (convert, rescale, add, subtract, multiply, divide, saturate), `shift_round`, `div_round` |

## Quick start

```python
from qformat import QFormat

q15 = QFormat(15, 16)                 # Q1.15, the usual audio format
half = q15.from_float(0.5)            # 16384
print(half, q15.to_float(half))       # 16384 0.5

k = q15.from_float(0.25)
print(q15.to_float(q15.mul(half, k))) # 0.125
print(q15.add(q15.from_float(0.9), q15.from_float(0.9)))   # 32767, clipped
```

## The two rules

**Rounding is half away from zero.** `shift_round(5, 1)` is 3 and
`shift_round(-5, 1)` is -3. Python's `round()` is banker's rounding and the usual
C `(x + half) >> shift` is not, so the difference shows up on exact halves; this
package matches the C behaviour, which is what a firmware port will do.

**Overflow saturates.** Adding two values that sum past full scale returns the
largest representable value instead of wrapping. A wrap turns a small overshoot
into a full-scale sign flip, which in an audio or control path is much worse than
clipping. `mul` saturates the same way after the shift, and `div` saturates the
quotient.

Rescaling between formats (`to_format`) rounds when it drops fractional bits and
saturates when the value does not fit the narrower format.

## Example output

`python examples/demo.py`:

```
Formats
  format   raw range                     resolution   value range
  Q1.15         -32768 .. 32767        3.052e-05   -1.000000 .. +0.999969
  Q8.8          -32768 .. 32767        3.906e-03   -128.000000 .. +127.996094
  Q1.31    -2147483648 .. 2147483647   4.657e-10   -1.000000 .. +1.000000

Q1.15 conversion
     value      raw   back        error (LSB)
   +0.00000       0   +0.000000   +0.000
   +0.25000    8192   +0.250000   +0.000
   +0.50000   16384   +0.500000   +0.000
   +0.99900   32735   +0.998993   -0.232
   -0.50000  -16384   -0.500000   +0.000
   -1.00000  -32768   -1.000000   +0.000

Saturation instead of wrap
  0.9 + 0.9 in Q1.15
    raw: 29491 + 29491 = 32767
    as float: 0.99997 (the true sum is 1.8)
    wrapping would have produced a large negative number instead

First-order low pass, k = 0.25, step input 0 -> 0.5
  sample  float      fixed raw  fixed value  error (LSB)
       1  0.125000        4096  +0.125000     +0.00
       2  0.218750        7168  +0.218750     +0.00
       3  0.289062        9472  +0.289062     +0.00
       4  0.341797       11200  +0.341797     +0.00
       5  0.381348       12496  +0.381348     +0.00
       6  0.411011       13468  +0.411011     +0.00
       7  0.433258       14197  +0.433258     +0.00
       8  0.449944       14744  +0.449951     +0.25

Multiplication rounding, Q8.8
  (1/256) * 0.5 = 0.001953125, one half step in Q8.8
  raw 1 * raw 128 -> raw 1 (rounded away from zero)
```

The error column is in least significant bits, so it is the error the firmware
would see, not a percentage. The run is deterministic: no clock, no randomness.

## Tests

```
python -m pytest -q
```

The suite covers format description and limits, round-trip conversion, exact raw
round trips, saturation on conversion, add, subtract, multiply and divide,
half-away-from-zero rounding for both shifts and division, rescaling between
formats, division by zero, NaN rejection, and format validation.

## Notes and limits

- Widths are limited to what Python integers hold comfortably. A C port has to
  choose the storage type itself, and `mul_wide` exists because the product of two
  16-bit values does not fit in 16 bits.
- No vector or block API. One value at a time, which is what a control loop
  usually needs and what keeps the rounding obvious.
- No reciprocal or square-root helpers, no trig tables, no PID. Those are the
  natural next layer and are deliberately not in this repo.
- Saturation is not a substitute for range design. If a signal can exceed full
  scale by a large margin, fix the scaling instead of relying on the clamp.
- Everything runs in CPython on a laptop. Nothing here has been compiled or run
  on a target, and no claims are made about instruction counts or timing.

## Layout

```
qformat/             package
tests/               pytest suite
examples/demo.py     the run above
```
