# Requirements Document

## 1. Overview
The project is a simple command‑line to‑do list application. Users can add, view, complete, and delete tasks. All tasks are persisted in a JSON file so the list survives between program executions.

## 2. Users
- **End‑user**: Anyone who runs the command‑line tool to manage personal tasks.
- **Developer**: Future maintainers who will extend or fix the tool.

## 3. Functional Requirements
| ID | Description |
|----|-------------|
| **FR-1** | The application shall accept the command `add <description>` to create a new task with the given description. The new task receives a unique integer ID and a status of `pending`.
| **FR-2** | The application shall accept the command `list` to display all tasks, showing ID, description, and status (`pending` or `completed`).
| **FR-3** | The application shall accept the command `complete <id>` to mark the task with the supplied ID as `completed`.
| **FR-4** | The application shall accept the command `delete <id>` to remove the task with the supplied ID from the list.
| **FR-5** | The application shall store the complete task list in a JSON file named `tasks.json` in the current working directory. The file is read on start‑up and written after any modification.
| **FR-6** | The application shall display a clear, human‑readable error message when a command is malformed or references a non‑existent ID.

## 4. Non‑Functional Requirements
- **NFR-1**: Implementation must use only Python 3.10+ standard library modules (e.g., `argparse`, `json`, `os`).
- **NFR-2**: All data is persisted to a single JSON file (`tasks.json`). The file format is an array of objects with keys `id`, `description`, and `status`.
- **NFR-3**: The program shall exit with a non‑zero status code on error.
- **NFR-4**: Error messages must be concise and indicate the problem (e.g., "Task ID 5 does not exist").
- **NFR-5**: The tool shall run on Windows, macOS, and Linux without external dependencies.

## 5. Acceptance Criteria
| ID | Test (Input → Expected Result) | Verifies |
|----|--------------------------------|----------|
| **AC-1** | Run `todo add "Buy milk"` → Exit code 0, `tasks.json` now contains a task with `id: 1`, `description: "Buy milk"`, `status: "pending"`. | FR-1, FR-5 |
| **AC-2** | Run `todo list` after AC‑1 → Output includes line `1. [pending] Buy milk`. | FR-2 |
| **AC-3** | Run `todo complete 1` → Exit code 0, task with `id: 1` now has `status: "completed"` in `tasks.json`. | FR-3, FR-5 |
| **AC-4** | Run `todo list` after AC‑3 → Output includes line `1. [completed] Buy milk`. | FR-2 |
| **AC-5** | Run `todo delete 1` → Exit code 0, `tasks.json` no longer contains a task with `id: 1`. | FR-4, FR-5 |
| **AC-6** | Run `todo complete 99` (non‑existent ID) → Exit code non‑zero, error message `Task ID 99 does not exist`. | FR-6 |
| **AC-7** | Run `todo add` without description → Exit code non‑zero, error message `Missing task description`. | FR-6 |

## 6. Out of Scope
- Editing an existing task’s description.
- Adding due dates, priorities, or tags.
- Synchronisation across multiple devices or users.
- Graphical user interface; only command‑line interaction is required.
- Concurrency handling for simultaneous writes.

## 7. Assumptions
- The user has Python 3.10+ installed and runs the tool from a terminal.
- The current working directory is writable and will contain `tasks.json`.
- Task IDs are assigned sequentially starting at 1 and are never reused after deletion.
- No more than a few hundred tasks will be stored, so loading the entire JSON file into memory is acceptable.
