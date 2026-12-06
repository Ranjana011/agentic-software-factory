"""Tests for the pure conversion functions in src/temperature.py."""

import pytest

from temperature import convert_c_to_f, convert_f_to_c


# --- AC1: Celsius -> Fahrenheit -------------------------------------------

def test_ac1_celsius_to_fahrenheit():
    """AC1: 100 °C must convert to 212 °F."""
    assert convert_c_to_f(100) == pytest.approx(212.0)


def test_ac1_zero_celsius():
    """AC1: 0 °C must convert to 32 °F (freezing point)."""
    assert convert_c_to_f(0) == pytest.approx(32.0)


def test_ac1_negative_celsius():
    """AC1: -40 °C must convert to -40 °F (the crossover point)."""
    assert convert_c_to_f(-40) == pytest.approx(-40.0)


def test_ac1_fractional_celsius():
    """AC1: fractional input, e.g. 37 °C -> 98.6 °F."""
    assert convert_c_to_f(37) == pytest.approx(98.6)


# --- AC2: Fahrenheit -> Celsius -------------------------------------------

def test_ac2_fahrenheit_to_celsius():
    """AC2: 212 °F must convert to 100 °C."""
    assert convert_f_to_c(212) == pytest.approx(100.0)


def test_ac2_zero_fahrenheit():
    """AC2: 32 °F must convert to 0 °C."""
    assert convert_f_to_c(32) == pytest.approx(0.0)


def test_ac2_negative_fahrenheit():
    """AC2: -40 °F must convert to -40 °C."""
    assert convert_f_to_c(-40) == pytest.approx(-40.0)


def test_ac2_fractional_fahrenheit():
    """AC2: 98.6 °F must convert to 37 °C."""
    assert convert_f_to_c(98.6) == pytest.approx(37.0)


# --- AC3: round-trip consistency -------------------------------------------

def test_ac3_round_trip_c_to_f_to_c():
    """AC3: converting C -> F -> C must return the original value."""
    for value in (-100.0, -40.0, 0.0, 37.0, 100.0, 1000.0):
        assert convert_f_to_c(convert_c_to_f(value)) == pytest.approx(value)


def test_ac3_round_trip_f_to_c_to_f():
    """AC3: converting F -> C -> F must return the original value."""
    for value in (-200.0, -40.0, 32.0, 98.6, 212.0, 500.0):
        assert convert_c_to_f(convert_f_to_c(value)) == pytest.approx(value)


# --- Edge cases -------------------------------------------------------------

def test_edge_zero_input():
    """Edge: 0 as input works for both directions."""
    assert convert_c_to_f(0) == pytest.approx(32.0)
    assert convert_f_to_c(0) == pytest.approx(-17.77777777777778)


def test_edge_very_large_value():
    """Edge: very large magnitudes do not overflow and stay consistent."""
    big = 1e6
    assert convert_c_to_f(big) == pytest.approx(big * 9 / 5 + 32)
    assert convert_f_to_c(big) == pytest.approx((big - 32) * 5 / 9)


def test_edge_very_small_value():
    """Edge: very small magnitudes stay consistent."""
    tiny = 1e-9
    assert convert_c_to_f(tiny) == pytest.approx(32.0 + tiny * 9 / 5)
    assert convert_f_to_c(tiny) == pytest.approx((tiny - 32) * 5 / 9)


def test_edge_int_input_accepted():
    """Edge: integer inputs are accepted and produce float results."""
    result = convert_c_to_f(100)
    assert result == pytest.approx(212.0)
    assert isinstance(result, float)


def test_edge_invalid_string_raises():
    """Edge: passing a non-numeric string raises TypeError."""
    with pytest.raises(TypeError):
        convert_c_to_f("hot")
    with pytest.raises(TypeError):
        convert_f_to_c("cold")


def test_edge_none_raises():
    """Edge: passing None raises TypeError."""
    with pytest.raises(TypeError):
        convert_c_to_f(None)
    with pytest.raises(TypeError):
        convert_f_to_c(None)