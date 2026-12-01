import pytest

from src.tasks import (
    get_next_id,
    add_task,
    list_tasks,
    complete_task,
    delete_task,
)

# Helper to create a fresh task list

def empty_tasks():
    return []

# AC‑1 – add task

def test_ac1_add_task():
    tasks = empty_tasks()
    new = add_task(tasks, "Buy milk")
    assert new == {"id": 1, "description": "Buy milk", "status": "pending"}
    assert tasks == [new]

# AC‑2 – list after add

def test_ac2_list_after_add():
    tasks = empty_tasks()
    add_task(tasks, "Buy milk")
    add_task(tasks, "Read book")
    lst = list_tasks(tasks)
    assert lst == [
        (1, "pending", "Buy milk"),
        (2, "pending", "Read book"),
    ]

# AC‑3 – complete task

def test_ac3_complete_task():
    tasks = empty_tasks()
    add_task(tasks, "Buy milk")
    complete_task(tasks, 1)
    assert tasks[0]["status"] == "completed"

# AC‑4 – list after complete

def test_ac4_list_after_complete():
    tasks = empty_tasks()
    add_task(tasks, "Buy milk")
    complete_task(tasks, 1)
    lst = list_tasks(tasks)
    assert lst == [(1, "completed", "Buy milk")]

# AC‑5 – delete task

def test_ac5_delete_task():
    tasks = empty_tasks()
    add_task(tasks, "Buy milk")
    delete_task(tasks, 1)
    assert tasks == []

# AC‑6 – complete non‑existent

def test_ac6_complete_invalid_id():
    tasks = empty_tasks()
    add_task(tasks, "Buy milk")
    with pytest.raises(ValueError, match="Task ID 99 does not exist"):
        complete_task(tasks, 99)

# AC‑7 – add without description

def test_ac7_add_missing_description():
    tasks = empty_tasks()
    with pytest.raises(ValueError, match="Missing task description"):
        add_task(tasks, "")
    with pytest.raises(ValueError, match="Missing task description"):
        add_task(tasks, "   ")

# Edge case: get_next_id on empty and after deletions

def test_get_next_id_edge_cases():
    tasks = empty_tasks()
    assert get_next_id(tasks) == 1
    t1 = add_task(tasks, "Task 1")
    assert get_next_id(tasks) == 2
    t2 = add_task(tasks, "Task 2")
    assert get_next_id(tasks) == 3
    delete_task(tasks, t2["id"])
    delete_task(tasks, t1["id"])
    assert get_next_id(tasks) == 3

# Edge case: delete non-existent

def test_delete_invalid_id():
    tasks = empty_tasks()
    add_task(tasks, "Task 1")
    with pytest.raises(ValueError, match="Task ID 99 does not exist"):
        delete_task(tasks, 99)

# Edge case: list empty

def test_list_empty():
    tasks = empty_tasks()
    assert list_tasks(tasks) == []

# Edge case: complete already completed

def test_complete_already_completed():
    tasks = empty_tasks()
    add_task(tasks, "Task 1")
    complete_task(tasks, 1)
    # Completing again should not raise error and keep status
    complete_task(tasks, 1)
    assert tasks[0]["status"] == "completed"
