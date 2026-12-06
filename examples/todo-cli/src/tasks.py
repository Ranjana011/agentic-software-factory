"""tasks.py

Pure‑function implementations of the core to‑do list operations.  All functions
operate on an in‑memory ``list`` of task dictionaries and mutate that list in‑
place where appropriate.  The data model matches the JSON format described in
the design document.
"""

from __future__ import annotations

from typing import List, Dict, Tuple


# Global counter for the next task ID. Starts at 1.
_next_id = 1


def get_next_id(tasks: List[Dict]) -> int:
    """Return the next integer ID for a new task.

    IDs are sequential, starting at 1, and are never reused after deletion.
    The counter is incremented each time a task is added.
    """
    return _next_id


def add_task(tasks: List[Dict], description: str) -> Dict:
    """Create a new pending task, append it to *tasks* and return the new task.

    Raises:
        ValueError – if *description* is empty or only whitespace.
    """
    if not description or description.strip() == "":
        raise ValueError("Missing task description")
    task_id = get_next_id(tasks)
    new_task = {"id": task_id, "description": description, "status": "pending"}
    tasks.append(new_task)
    # Increment global counter for next ID
    global _next_id
    _next_id += 1
    return new_task


def list_tasks(tasks: List[Dict]) -> List[Tuple[int, str, str]]:
    """Return a list of tuples ``(id, status, description)`` sorted by ID.

    No exceptions are raised.
    """
    sorted_tasks = sorted(tasks, key=lambda t: t["id"])
    return [(t["id"], t["status"], t["description"]) for t in sorted_tasks]


def _find_task(tasks: List[Dict], task_id: int) -> Dict:
    """Helper to locate a task by *task_id*.

    Returns the task dict if found, otherwise raises ``ValueError``.
    """
    for task in tasks:
        if task["id"] == task_id:
            return task
    raise ValueError(f"Task ID {task_id} does not exist")


def complete_task(tasks: List[Dict], task_id: int) -> None:
    """Mark the task with *task_id* as completed.

    Raises:
        ValueError – if *task_id* does not exist.
    """
    task = _find_task(tasks, task_id)
    task["status"] = "completed"


def delete_task(tasks: List[Dict], task_id: int) -> None:
    """Remove the task with *task_id* from *tasks*.

    Raises:
        ValueError – if *task_id* does not exist.
    """
    task = _find_task(tasks, task_id)
    tasks.remove(task)
