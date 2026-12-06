# TempConvert – Simple Temperature Conversion CLI

**One‑line description:** A tiny command‑line utility that converts temperatures between Celsius and Fahrenheit.

---

## Features
- Convert a numeric temperature from Celsius to Fahrenheit or vice‑versa.
- Pure business logic in `src/temperature.py` – easy to unit‑test.
- Simple `argparse` based CLI (`src/cli.py`).
- No external dependencies – works with the Python standard library only.

---

## Requirements
- Python **3.10** or newer (the project uses type‑hints and `from __future__ import annotations`).

---

## Installation
The project is self‑contained; just clone the repository and you are ready to go. No `pip install` is required.

```bash
# Clone the repo (example)
git clone https://github.com/yourname/temp-converter.git
cd temp-converter
```

---

## Usage
Run the script directly with Python, passing the temperature value and the unit flag.

```bash
# Convert 100 °C to Fahrenheit
python src/main.py 100 -c
```
**Output**
```
212.00 °F
```

```bash
# Convert 32 °F to Celsius
python src/main.py 32 -f
```
**Output**
```
0.00 °C
```

The `-c` flag indicates the input is Celsius (output will be Fahrenheit). The `-f` flag indicates the input is Fahrenheit.

---

## Project Structure
```
.
├── docs/                # Design and requirements documents
│   ├── design.md
│   └── requirements.md
├── src/                 # Source code
│   ├── cli.py           # Argument‑parsing helpers
│   ├── main.py          # Entry point
│   └── temperature.py   # Pure conversion functions
├── tests/               # pytest test suite
│   ├── test_cli.py
│   ├── test_main.py
│   └── test_temperature.py
└── README.md            # ← You are here
```

---

## Running the Tests
The test suite uses **pytest** (which is bundled with the development environment). From the project root:

```bash
pytest
```
You should see all tests pass.

---

## How this was built
1. **Requirements** – captured in [`docs/requirements.md`](docs/requirements.md).
2. **Design** – outlined in [`docs/design.md`](docs/design.md).
3. **Code** – pure conversion logic (`src/temperature.py`), CLI helpers (`src/cli.py`), and the entry point (`src/main.py`).
4. **Tests** – unit tests for the conversion functions, CLI parsing, and end‑to‑end execution (`tests/`).
5. **Debugging** – iterative runs of the script and the test suite to ensure correct behaviour.
6. **Documentation** – this README and the two markdown files in `docs/`.

---

*Happy converting!*