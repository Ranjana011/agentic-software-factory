"""storage.py

Utility functions for loading and saving the task list to a JSON file.

The functions are deliberately small and pure‑except‑for‑I/O so they can be
unit‑tested easily.
"""

from __future__ import annotations

import json
import os
from typing import List, Dict


def load_tasks(file_path: str) -> List[Dict]:
    """Read *file_path* and return a list of task dictionaries.

    If the file does not exist, an empty list is returned.  Any other I/O error
    (e.g., permission denied) is propagated as ``OSError``.
    """
    if not os.path.exists(file_path):
        return []
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            # Ensure we always return a list – the JSON file is expected to be an array.
            if isinstance(data, list):
                return data
            # If the file contains something else, treat it as corrupted.
            raise OSError(f"Unexpected JSON format in {file_path}")
    except OSError:
        # Re‑raise to let the caller decide how to handle it.
        raise
    except json.JSONDecodeError as exc:
        # Wrap JSON errors as OSError for consistency with the design.
        raise OSError(f"Could not decode JSON in {file_path}: {exc}")


def save_tasks(tasks: List[Dict], file_path: str) -> None:
    """Write *tasks* to *file_path* as pretty‑printed JSON.

    The directory is created if it does not exist.  Any I/O problem raises
    ``OSError`` which the CLI will translate to a user‑visible ``RuntimeError``.
    """
    # Ensure the directory exists – ``os.makedirs`` with ``exist_ok`` is safe.
    os.makedirs(os.path.dirname(file_path) or ".", exist_ok=True)
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(tasks, f, indent=2, sort_keys=False)
    except OSError:
        raise
