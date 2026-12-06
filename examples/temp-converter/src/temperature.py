"""Pure temperature conversion logic.

This module contains the core conversion functions used by the CLI.
"""

from __future__ import annotations


def convert_c_to_f(value: float) -> float:
    """Convert Celsius to Fahrenheit.

    Parameters
    ----------
    value: float
        Temperature in Celsius.

    Returns
    -------
    float
        Temperature in Fahrenheit.
    """
    return value * 9.0 / 5.0 + 32.0


def convert_f_to_c(value: float) -> float:
    """Convert Fahrenheit to Celsius.

    Parameters
    ----------
    value: float
        Temperature in Fahrenheit.

    Returns
    -------
    float
        Temperature in Celsius.
    """
    return (value - 32.0) * 5.0 / 9.0


def round_value(value: float, precision: int) -> float:
    """Round a value to a given precision.

    Parameters
    ----------
    value: float
        The value to round.
    precision: int
        Number of decimal places. Must be non‑negative.

    Returns
    -------
    float
        Rounded value.

    Raises
    ------
    ValueError
        If ``precision`` is negative.
    """
    if precision < 0:
        raise ValueError("Precision must be non‑negative")
    return round(value, precision)


__all__ = [
    "convert_c_to_f",
    "convert_f_to_c",
    "round_value",
]
