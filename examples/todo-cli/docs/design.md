# Design Document

## 1. Architecture overview
The tool is a tiny command‑line application built around three pure‑function modules:
* **storage.py** – handles reading and writing the JSON file.
* **tasks.py** – implements the core task operations (add, list, complete, delete) on an in‑memory list of task dictionaries.
* **main.py** – the entry point that parses `sys.argv` (via `argparse`), calls the pure functions, prints human‑readable output and translates raised exceptions into exit codes.
All business logic lives in plain functions that accept data and return new data, making them trivially unit‑testable.

## 2. File layout
```
src/
│   main.py          # CLI entry point, only I/O here
│   tasks.py         # Public task‑manipulation functions
│   storage.py       # JSON load/save helpers
│   __init__.py      # makes src importable
```

## 3. Modules and functions
### `storage.py`
```python
def load_tasks(file_path: str) -> list[dict]:
    """Read *file_path* and return a list of task dicts.
    If the file does not exist, returns an empty list.
    Raises:
        OSError – if the file cannot be read for reasons other than missing.
    """

def save_tasks(tasks: list[dict], file_path: str) -> None:
    """Write *tasks* to *file_path* as pretty‑printed JSON.
    Raises:
        OSError – if the file cannot be written.
    """
```
### `tasks.py`
```python
def get_next_id(tasks: list[dict]) -> int:
    """Return the next integer ID (max existing + 1, starting at 1)."""

def add_task(tasks: list[dict], description: str) -> dict:
    """Create a new pending task, append it to *tasks* and return the new task.
    Raises:
        ValueError – if *description* is empty or only whitespace.
    """

def list_tasks(tasks: list[dict]) -> list[tuple[int, str, str]]:
    """Return a list of tuples ``(id, status, description)`` sorted by ID.
    No exceptions are raised.
    """

def complete_task(tasks: list[dict], task_id: int) -> None:
    """Mark the task with *task_id* as completed.
    Raises:
        ValueError – if *task_id* does not exist.
    """

def delete_task(tasks: list[dict], task_id: int) -> None:
    """Remove the task with *task_id* from *tasks*.
    Raises:
        ValueError – if *task_id* does not exist.
    """
```
All functions mutate the supplied ``tasks`` list in‑place; this keeps the API simple for the CLI.

## 4. Data model and storage format
A **task** is a JSON object with three keys:
```json
{
  "id": 1,
  "description": "Buy milk",
  "status": "pending"   // or "completed"
}
```
The file ``tasks.json`` contains a JSON array of such objects, e.g.:
```json
[
  {"id":1,"description":"Buy milk","status":"pending"},
  {"id":2,"description":"Read book","status":"completed"}
]
```
The order in the array is not significant; tasks are always presented sorted by ``id``.

## 5. Error handling rules
* All user‑visible errors are raised as ``ValueError`` with a concise message (e.g. "Missing task description", "Task ID 99 does not exist").
* The CLI catches ``ValueError`` and prints the message to ``stderr``; it then exits with status code ``1``.
* Any ``OSError`` from file I/O is re‑raised as ``RuntimeError`` with a short description and also results in exit code ``1``.
* Successful commands exit with code ``0``.

## 6. How to run the program
```bash
# Add a task
python src/main.py add "Buy milk"

# List all tasks
python src/main.py list

# Mark a task as completed
python src/main.py complete 1

# Delete a task
python src/main.py delete 1
```
The script expects the current working directory to be writable; ``tasks.json`` will be created automatically on the first write.

## 7. Test plan
| Acceptance Criterion | Test function (in ``tests/``) |
|----------------------|-------------------------------|
| AC‑1 – add task      | ``test_ac1_add_task`` |
| AC‑2 – list after add| ``test_ac2_list_after_add`` |
| AC‑3 – complete task | ``test_ac3_complete_task`` |
| AC‑4 – list after complete | ``test_ac4_list_after_complete`` |
| AC‑5 – delete task   | ``test_ac5_delete_task`` |
| AC‑6 – complete non‑existent | ``test_ac6_complete_invalid_id`` |
| AC‑7 – add without description | ``test_ac7_add_missing_description`` |

Each test will invoke the public functions from ``tasks.py`` and ``storage.py`` directly, avoiding any ``input``/``print``. File system interactions are performed in a temporary directory provided by ``pytest`` fixtures.
