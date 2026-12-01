"""main.py

Command‑line entry point for the to‑do list application.

The CLI parses sub‑commands using :pymod:`argparse` and delegates all business
logic to the pure functions in :pymod:`tasks` and :pymod:`storage`.  Errors are
converted to the exit codes described in the design document.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import storage, tasks

# Default file name for persistence – placed in the current working directory.
DEFAULT_TASK_FILE = Path("tasks.json")


def _load() -> list[dict]:
    """Load tasks from ``DEFAULT_TASK_FILE`` handling I/O errors.

    Returns the list of task dictionaries.  Any ``OSError`` is wrapped in a
    ``RuntimeError`` with a concise message.
    """
    try:
        return storage.load_tasks(str(DEFAULT_TASK_FILE))
    except OSError as exc:
        raise RuntimeError(f"Failed to load tasks: {exc}") from exc


def _save(tasks_list: list[dict]) -> None:
    """Save *tasks_list* to ``DEFAULT_TASK_FILE`` handling I/O errors.

    ``RuntimeError`` is raised on failure to keep the CLI error handling simple.
    """
    try:
        storage.save_tasks(tasks_list, str(DEFAULT_TASK_FILE))
    except OSError as exc:
        raise RuntimeError(f"Failed to save tasks: {exc}") from exc


def _cmd_add(args: argparse.Namespace) -> int:
    task_list = _load()
    # ``add_task`` may raise ValueError for empty description.
    tasks.add_task(task_list, args.description)
    _save(task_list)
    print(f"Added task {task_list[-1]['id']}")
    return 0


def _cmd_list(_: argparse.Namespace) -> int:
    task_list = _load()
    for task_id, status, description in tasks.list_tasks(task_list):
        print(f"{task_id}\t{status}\t{description}")
    return 0


def _cmd_complete(args: argparse.Namespace) -> int:
    task_list = _load()
    tasks.complete_task(task_list, args.id)
    _save(task_list)
    print(f"Completed task {args.id}")
    return 0


def _cmd_delete(args: argparse.Namespace) -> int:
    task_list = _load()
    tasks.delete_task(task_list, args.id)
    _save(task_list)
    print(f"Deleted task {args.id}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="todo", description="Simple CLI to‑do list")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # add command
    parser_add = subparsers.add_parser("add", help="Add a new task")
    parser_add.add_argument("description", help="Task description")
    parser_add.set_defaults(func=_cmd_add)

    # list command
    parser_list = subparsers.add_parser("list", help="List all tasks")
    parser_list.set_defaults(func=_cmd_list)

    # complete command
    parser_complete = subparsers.add_parser("complete", help="Mark a task as completed")
    parser_complete.add_argument("id", type=int, help="ID of the task to complete")
    parser_complete.set_defaults(func=_cmd_complete)

    # delete command
    parser_delete = subparsers.add_parser("delete", help="Delete a task")
    parser_delete.add_argument("id", type=int, help="ID of the task to delete")
    parser_delete.set_defaults(func=_cmd_delete)

    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point used by ``python -m src.main`` or the ``src/main.py`` script.

    Returns an exit status integer.  All uncaught ``ValueError`` instances are
    reported to ``stderr`` with exit code ``1``.  ``RuntimeError`` (wrapping I/O
    problems) is treated the same way.
    """
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except ValueError as ve:
        print(str(ve), file=sys.stderr)
        return 1
    except RuntimeError as re:
        print(str(re), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
