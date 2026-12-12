import pytest

from qformat import QFormat, div_round, shift_round

Q15 = QFormat(15, 16)
Q8_8 = QFormat(8, 16)
Q31 = QFormat(31, 32)


def test_format_description():
    assert Q15.scale == 32768
    assert Q15.resolution == 1.0 / 32768
    assert Q15.max_raw == 32767
    assert Q15.min_raw == -32768
    assert Q15.max_value == 32767 / 32768
    assert Q15.min_value == -1.0
    assert str(Q15) == "Q1.15"
    assert str(Q8_8) == "Q8.8"


def test_round_trip_conversion():
    for value in (0.0, 0.5, -0.5, 0.25, -0.75, 0.999, -1.0):
        raw = Q15.from_float(value)
        assert abs(Q15.to_float(raw) - value) <= Q15.resolution


def test_known_raw_values():
    assert Q15.from_float(0.5) == 16384
    assert Q15.from_float(-0.5) == -16384
    assert Q8_8.from_float(1.5) == 384
    assert Q31.from_float(0.5) == 1 << 30


def test_conversion_saturates_instead_of_wrapping():
    assert Q15.from_float(2.0) == 32767
    assert Q15.from_float(-2.0) == -32768
    assert Q15.from_float(float("inf")) == 32767
    assert Q15.from_float(float("-inf")) == -32768


def test_nan_is_rejected():
    with pytest.raises(ValueError):
        Q15.from_float(float("nan"))


def test_raw_values_round_trip_exactly():
    for raw in (0, 1, -1, 12345, -12345, 32767, -32768):
        assert Q15.from_float(Q15.to_float(raw)) == raw


def test_shift_round_rounds_half_away_from_zero():
    assert shift_round(5, 1) == 3
    assert shift_round(-5, 1) == -3
    assert shift_round(4, 1) == 2
    assert shift_round(-4, 1) == -2
    assert shift_round(7, 0) == 7
    with pytest.raises(ValueError):
        shift_round(1, -1)


def test_div_round_rounds_half_away_from_zero():
    assert div_round(3, 2) == 2
    assert div_round(-3, 2) == -2
    assert div_round(1, 2) == 1
    assert div_round(-1, 2) == -1
    assert div_round(10, 3) == 3
    with pytest.raises(ZeroDivisionError):
        div_round(1, 0)


def test_multiplication():
    assert Q8_8.mul(Q8_8.from_float(1.5), Q8_8.from_float(1.5)) == Q8_8.from_float(2.25)
    assert Q8_8.mul(Q8_8.from_float(-1.5), Q8_8.from_float(1.5)) == Q8_8.from_float(-2.25)
    assert Q15.mul(Q15.from_float(0.5), Q15.from_float(0.5)) == 8192


def test_multiplication_rounds_a_half_step_up():
    one_lsb = Q8_8.from_float(1.0 / 256)
    half = Q8_8.from_float(0.5)
    assert Q8_8.mul(one_lsb, half) == 1


def test_multiplication_stays_inside_the_range():
    # 0.99997 squared is 0.99994, which is 32766 raw: just below full scale.
    assert Q15.mul(Q15.max_raw, Q15.max_raw) == 32766
    assert Q15.mul(Q15.min_raw, Q15.min_raw) == 32767
    assert Q15.mul(Q15.min_raw, Q15.max_raw) == Q15.min_raw + 1


def test_addition_and_subtraction_saturate():
    assert Q15.add(Q15.from_float(0.9), Q15.from_float(0.9)) == 32767
    assert Q15.sub(Q15.from_float(-0.9), Q15.from_float(0.9)) == -32768
    assert Q15.add(Q15.from_float(0.25), Q15.from_float(0.25)) == Q15.from_float(0.5)


def test_division():
    assert Q8_8.div(Q8_8.from_float(1.0), Q8_8.from_float(2.0)) == Q8_8.from_float(0.5)
    assert Q8_8.div(Q8_8.from_float(-1.0), Q8_8.from_float(4.0)) == Q8_8.from_float(-0.25)
    with pytest.raises(ZeroDivisionError):
        Q8_8.div(Q8_8.from_float(1.0), 0)


def test_division_saturates():
    small = Q8_8.from_float(0.01)
    assert small == 3
    assert Q8_8.div(Q8_8.max_raw, small) == Q8_8.max_raw


def test_rescaling_between_formats():
    raw15 = Q15.from_float(0.5)
    assert Q15.to_format(raw15, QFormat(7, 8)) == 64
    assert QFormat(7, 8).to_format(64, Q15) == 16384
    assert Q15.to_format(Q15.max_raw, QFormat(7, 8)) == 127


def test_saturation_limits():
    assert Q15.saturate(40000) == 32767
    assert Q15.saturate(-40000) == -32768
    assert Q15.saturate(123) == 123


def test_invalid_formats_are_rejected():
    with pytest.raises(ValueError):
        QFormat(0, 16)
    with pytest.raises(ValueError):
        QFormat(16, 16)
    with pytest.raises(ValueError):
        QFormat(15, 1)


def test_wide_product_is_exact():
    a = Q15.from_float(0.75)
    b = Q15.from_float(0.5)
    assert Q15.mul_wide(a, b) == a * b
