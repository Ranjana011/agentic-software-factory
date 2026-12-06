"""Tests for the CLI argument parsing in src/cli.py."""

import pytest

from cli import build_parser, parse_args


def test_ac4_parser_requires_value():
    """AC4: a numeric value argument is required."""
    parser = build_parser()
    with pytest.raises(SystemExit):
        parser.parse_args([])


def test_ac4_parser_requires_unit_flag():
    """AC4: a unit flag (-c or -f) is required."""
    parser = build_parser()
    with pytest.raises(SystemExit):
        parser.parse_args(["100"])


def test_ac4_parse_celsius_flag():
    """AC4: -c flag is parsed and marks the input as Celsius."""
    ns = parse_args(["100", "-c"])
    assert ns.value == "100"  # design: value is kept as text; main() converts it
    assert ns.unit == "c"     # design: the flag is stored as unit = "c" or "f"


def test_ac4_parse_fahrenheit_flag():
    """AC4: -f flag is parsed and marks the input as Fahrenheit."""
    ns = parse_args(["212", "-f"])
    assert ns.value == "212"
    assert ns.unit == "f"


def test_ac4_negative_value():
    """AC4: negative numeric values are accepted."""
    ns = parse_args(["-40", "-c"])
    assert ns.value == "-40"


def test_ac4_float_value():
    """AC4: float values are accepted."""
    ns = parse_args(["98.6", "-f"])
    assert float(ns.value) == pytest.approx(98.6)


def test_ac4_invalid_value_rejected():
    """AC4: non-numeric values are rejected with exit code 1 (design: main() checks the value)."""
    from main import main
    assert main(["hot", "-c"]) == 1


def test_ac4_no_flag_rejected():
    """AC4: providing a value without a unit flag is rejected."""
    parser = build_parser()
    with pytest.raises(SystemExit):
        parser.parse_args(["100"])