"""Entry point for the temperature conversion utility.

The :func:`main` function orchestrates argument parsing, conversion, rounding and
output.  It returns an exit status code so that the script can be invoked with
``python -m src.main`` or executed directly.
"""

from __future__ import annotations

import sys
from typing import List

from cli import parse_args
from temperature import convert_c_to_f, convert_f_to_c, round_value


def main(argv: List[str] | None = None) -> int:
    """Process arguments and perform the conversion.

    Parameters
    ----------
    argv: list[str] | None
        List of command‑line arguments *excluding* the program name.  If ``None``
        the function uses ``sys.argv[1:]``.

    Returns
    -------
    int
        Exit status code: ``0`` on success, ``1`` on error.
    """
    if argv is None:
        argv = sys.argv[1:]

    try:
        ns = parse_args(argv)
        # Convert the value string to float, raising ValueError if invalid.
        try:
            value = float(ns.value)
        except ValueError:
            raise ValueError(f"Invalid numeric value: {ns.value}")

        if ns.unit == "c":
            result = convert_c_to_f(value)
            unit_abbr = "°F"
        else:
            result = convert_f_to_c(value)
            unit_abbr = "°C"

        rounded = round_value(result, ns.precision)
        # Format with the requested precision; use f-string formatting.
        fmt = f"{{:.{ns.precision}f}}"
        print(fmt.format(rounded) + f" {unit_abbr}")
        return 0
    except SystemExit:
        # argparse exits on missing or invalid arguments (it already printed the usage
        # message); the design says every error returns exit code 1.
        return 1
    except Exception as exc:  # pragma: no cover - error path
        # Print to stderr and exit with status 1.
        print(exc, file=sys.stderr)
        return 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
