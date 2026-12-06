# Requirements Document

## 1. Overview
A lightweight command‑line utility that converts a temperature value from Celsius to Fahrenheit or vice‑versa. The tool accepts a numeric value and a unit flag, performs the conversion, and prints the result to stdout.

## 2. Users
- **End users**: Anyone who needs quick temperature conversions from the terminal (e.g., developers, sysadmins, hobbyists).
- **Developers**: The small Python team building the tool.

## 3. Functional Requirements
| ID | Description |
|----|-------------|
| FR‑1 | The tool must accept a numeric temperature value as the first positional argument. |
| FR‑2 | The tool must accept a unit flag (`-c`/`--celsius` or `-f`/`--fahrenheit`) indicating the input unit. |
| FR‑3 | If the unit flag is `-c`, the tool converts the value from Celsius to Fahrenheit. |
| FR‑4 | If the unit flag is `-f`, the tool converts the value from Fahrenheit to Celsius. |
| FR‑5 | The tool must output the converted value followed by the target unit abbreviation (`°F` or `°C`). |
| FR‑6 | The tool must support an optional `-p`/`--precision` flag to specify the number of decimal places (default 2). |
| FR‑7 | The tool must display a helpful usage message when invoked with `-h`/`--help` or with missing/invalid arguments. |

## 4. Non‑Functional Requirements
- **Language**: Python 3.10+ using only the standard library.
- **Execution**: The tool should run as a single script (`todo.py` or similar) that can be executed directly from the command line.
- **Error handling**: All errors (e.g., missing arguments, non‑numeric input, invalid flags) must produce clear, user‑friendly messages and exit with a non‑zero status code.
- **Precision**: Output must be rounded to the specified precision using standard rounding rules.
- **Performance**: Conversion is trivial; the tool should complete within milliseconds.
- **Testing**: The implementation must be fully testable via `pytest` in the `tests/` directory.

## 5. Acceptance Criteria
| ID | Test Scenario | Expected Result | FR(s) Covered |
|----|---------------|-----------------|---------------|
| AC‑1 | `python tempconv.py 100 -c` | Prints `212.00 °F` and exits 0 | FR‑1, FR‑2, FR‑3, FR‑5 |
| AC‑2 | `python tempconv.py 32 -f` | Prints `0.00 °C` and exits 0 | FR‑1, FR‑2, FR‑4, FR‑5 |
| AC‑3 | `python tempconv.py 0 -c -p 0` | Prints `32 °F` and exits 0 | FR‑1, FR‑2, FR‑3, FR‑6, FR‑5 |
| AC‑4 | `python tempconv.py abc -c` | Prints error “Invalid numeric value: abc” and exits 1 | FR‑1, FR‑2, FR‑7 |
| AC‑5 | `python tempconv.py 100` | Prints usage message and exits 1 | FR‑2, FR‑7 |
| AC‑6 | `python tempconv.py 100 -x` | Prints error “Unrecognized option: -x” and exits 1 | FR‑2, FR‑7 |
| AC‑7 | `python tempconv.py -h` | Displays help text containing both unit flags and precision option | FR‑7 |

## 6. Out of Scope
- GUI or web interface.
- Persistence of conversion history.
- Batch processing of multiple values in a single run.
- Integration with external APIs or services.

## 7. Assumptions
- Users will run the tool from a POSIX‑like shell (Windows CMD/PowerShell is acceptable but not required for the spec).
- The input value will fit within Python’s float precision.
- The tool will be invoked as a script; no package installation is required.
- The `-p` flag, if provided, will be a non‑negative integer.
