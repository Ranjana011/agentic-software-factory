"""Tests for the main() entry point in src/main.py."""

import pytest

from main import main


def test_ac1_main_celsius_to_fahrenheit(capsys):
    """AC1: main() converts Celsius to Fahrenheit and prints the result."""
    rc = main(["100", "-c"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "212" in out


def test_ac2_main_fahrenheit_to_celsius(capsys):
    """AC2: main() converts Fahrenheit to Celsius and prints the result."""
    rc = main(["212", "-f"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "100" in out


def test_ac3_main_rounds_to_two_decimals(capsys):
    """AC3: main() rounds the result to two decimal places."""
    rc = main(["37", "-c"])
    out = capsys.readouterr().out
    assert rc == 0
    # 37 C = 98.6 F exactly
    assert "98.6" in out


def test_ac3_main_rounding(capsys):
    """AC3: main() rounds to two decimals (e.g. 0.1 C -> 32.18 F)."""
    rc = main(["0.1", "-c"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "32.18" in out


def test_ac5_main_negative_temperature(capsys):
    """AC5: main() handles negative temperatures."""
    rc = main(["-40", "-c"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "-40" in out


def test_main_missing_args_returns_error(capsys):
    """Edge case: missing required arguments should return a non-zero exit code."""
    rc = main([])
    assert rc != 0


def test_main_invalid_value_returns_error(capsys):
    """Edge case: non-numeric value should return a non-zero exit code."""
    rc = main(["hot", "-c"])
    assert rc != 0