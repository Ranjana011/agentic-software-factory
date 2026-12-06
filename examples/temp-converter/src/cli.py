"""Command‑line interface helpers.

The :func:`build_parser` function creates an ``argparse.ArgumentParser`` with the
required options.  :func:`parse_args` simply forwards to the parser and returns
the parsed namespace.
"""

from __future__ import annotations

import argparse
from typing import List


def build_parser() -> argparse.ArgumentParser:
    """Return a configured :class:`argparse.ArgumentParser`.

    The parser accepts a positional numeric value, a unit flag, and an optional
    precision flag.  It is intentionally simple so that it can be reused in
    tests.
    """
    parser = argparse.ArgumentParser(
        prog="tempconv",
        description="Convert temperatures between Celsius and Fahrenheit.",
    )
    parser.add_argument(
        "value",
        type=str,
        help="Numeric temperature value to convert.",
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "-c",
        "--celsius",
        dest="unit",
        action="store_const",
        const="c",
        help="Input value is in Celsius; convert to Fahrenheit.",
    )
    group.add_argument(
        "-f",
        "--fahrenheit",
        dest="unit",
        action="store_const",
        const="f",
        help="Input value is in Fahrenheit; convert to Celsius.",
    )
    parser.add_argument(
        "-p",
        "--precision",
        type=int,
        default=2,
        help="Number of decimal places for the output (default: 2).",
    )
    return parser


def parse_args(argv: List[str]) -> argparse.Namespace:
    """Parse command‑line arguments.

    Parameters
    ----------
    argv: list[str]
        Argument list *excluding* the program name.

    Returns
    -------
    argparse.Namespace
        Parsed arguments.

    Raises
    ------
    argparse.ArgumentError
        If required arguments are missing or invalid.
    """
    parser = build_parser()
    return parser.parse_args(argv)


__all__ = ["build_parser", "parse_args"]
