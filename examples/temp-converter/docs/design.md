# Design Document

## 1. Architecture Overview
The tool is a single‑script command‑line utility that converts a numeric temperature between Celsius and Fahrenheit. Business logic lives in pure functions (`src/temperature.py`) so it can be unit‑tested without I/O. Argument parsing and user interaction are handled by `src/cli.py` and the entry point `src/main.py`. This keeps the logic testable and the CLI thin.

## 2. File Layout
```
src/
├── temperature.py   # conversion logic
├── cli.py           # argparse helpers
└── main.py          # entry point
```

## 3. Modules and Functions
### src/temperature.py
| Function | Signature | Returns | Raises |
|----------|-----------|---------|--------|
| `convert_c_to_f` | `convert_c_to_f(value: float) -> float` | Fahrenheit | None |
| `convert_f_to_c` | `convert_f_to_c(value: float) -> float` | Celsius | None |
| `round_value` | `round_value(value: float, precision: int) -> float` | Rounded value | `ValueError` if precision < 0 |

### src/cli.py
| Function | Signature | Returns | Raises |
|----------|-----------|---------|--------|
| `build_parser` | `build_parser() -> argparse.ArgumentParser` | Parser | None |
| `parse_args` | `parse_args(argv: list[str]) -> argparse.Namespace` | Namespace with `value`, `unit`, `precision` | `argparse.ArgumentError` for missing/invalid args |

### src/main.py
| Function | Signature | Returns | Raises |
|----------|-----------|---------|--------|
| `main` | `main(argv: list[str]) -> int` | Exit status (0/1) | None |

## 4. Data Model
No persistence. The program consumes a single numeric value and prints the converted value followed by `°F` or `°C`.

## 5. Error Handling
1. **Non‑numeric value** – `ValueError("Invalid numeric value: {input}")`.
2. **Missing unit flag** – `argparse` error → usage message.
3. **Unrecognized option** – `argparse` error.
4. **Negative precision** – `round_value` raises `ValueError("Precision must be non‑negative")`.
All exceptions are caught in `main`, printed to stderr, and the program exits with status 1.

## 6. How to Run
```bash
# Basic conversions
python src/main.py 100 -c          # 212.00 °F
python src/main.py 32 -f           # 0.00 °C

# Custom precision
python src/main.py 0 -c -p 0       # 32 °F

# Help
python src/main.py -h
```

## 7. Test Plan
| Acceptance Criterion | Test Function |
|----------------------|---------------|
| AC‑1 | `test_ac1_basic_c_to_f` |
| AC‑2 | `test_ac2_basic_f_to_c` |
| AC‑3 | `test_ac3_precision_zero` |
| AC‑4 | `test_ac4_invalid_numeric` |
| AC‑5 | `test_ac5_missing_unit` |
| AC‑6 | `test_ac6_unrecognized_option` |
| AC‑7 | `test_ac7_help_output` |

Each test imports the pure functions, simulates `sys.argv`, and asserts stdout, stderr, and exit code.
