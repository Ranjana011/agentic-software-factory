"""The orchestrator: runs the team through the software development lifecycle.

    idea -> Requirements -> Design -> Code -> Tests -> [run tests -> Debug] x N -> Docs -> report

The orchestrator itself is ordinary Python, not an AI. It decides the order of
stages, checks that each stage produced its document, runs the test suite
itself (so "tests pass" is a fact, not the AI's claim), and decides whether
the debugger is needed.
"""
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from agent.loop import Agent
from agent.tools import Toolbox

from .roles import ANALYST, ARCHITECT, DEBUGGER, DEVELOPER, DOCUMENTER, TESTER, Role

CONFTEST = '''"""Created by the factory: puts src/ on the import path for tests."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
'''

MAX_TEST_OUTPUT = 6000
MAX_REMINDERS = 2  # how often we remind an agent that forgot to save its file


@dataclass
class StageResult:
    name: str
    role: str
    seconds: float
    steps: int
    tool_calls: int
    tokens: int
    summary: str
    ok: bool = True


@dataclass
class TestRun:
    label: str
    passed: int
    failed: int
    ok: bool
    output: str = field(repr=False, default="")


class StageFailed(Exception):
    pass


def is_worse(new: "TestRun", old: "TestRun") -> bool:
    """Fewer passing tests, or the same number passing but more failing."""
    return new.passed < old.passed or (new.passed == old.passed and new.failed > old.failed)


class Factory:
    def __init__(self, llm, project_dir: str | Path, confirm: Callable[[str], bool],
                 max_fix_rounds: int = 3,
                 on_event: Callable[[str, dict], None] | None = None,
                 review: Callable[[str, Path], str] | None = None,
                 context_tokens: int | None = None, resume: bool = False):
        self.llm = llm
        self.root = Path(project_dir).resolve()
        self.confirm = confirm
        self.max_fix_rounds = max_fix_rounds
        self.on_event = on_event or (lambda kind, data: None)
        self.review = review  # optional human check after requirements and design
        self.context_tokens = context_tokens  # per-agent history budget (rate limits)
        self.resume = resume  # skip stages whose output already exists
        self.stages: list[StageResult] = []
        self.test_runs: list[TestRun] = []
        self.idea = ""

    # ---------------- helpers ----------------
    def scaffold(self) -> None:
        """Create the standard folder layout so every agent knows where things go."""
        for d in ("docs", "src", "tests"):
            (self.root / d).mkdir(parents=True, exist_ok=True)
        conftest = self.root / "conftest.py"
        if not conftest.exists():
            conftest.write_text(CONFTEST, encoding="utf-8")
        ini = self.root / "pytest.ini"  # makes the project its own pytest root
        if not ini.exists():
            ini.write_text("[pytest]\ntestpaths = tests\n", encoding="utf-8")

    def run_stage(self, name: str, role: Role, task: str, expect: str | None = None) -> StageResult:
        """Run one agent. `expect` is the file (or glob like 'src/*.py') it must create;
        if the agent forgets to save it, we remind it up to MAX_REMINDERS times."""
        if self.resume and expect and not self.missing(expect):
            result = StageResult(name, role.title, 0, 0, 0, 0,
                                 f"Skipped: {expect} already exists (resumed run).")
            self.stages.append(result)
            self.on_event("stage_skipped", {"result": result})
            return result
        self.on_event("stage_start", {"name": name, "role": role.title})
        toolbox = Toolbox(self.root, confirm=self.confirm, write_scope=role.write_scope,
                          shell_timeout=120)
        agent = Agent(self.llm, toolbox, max_steps=role.max_steps, on_event=self.on_event,
                      system_prompt=role.prompt, tool_names=role.tools,
                      context_tokens=self.context_tokens)
        start = time.time()
        try:
            summary = agent.ask(task)
            reminders = 0
            while expect and self.missing(expect) and reminders < MAX_REMINDERS:
                reminders += 1
                self.on_event("reminder", {"name": name, "expect": expect})
                summary = agent.ask(
                    f"{expect} has not been saved yet. Text in your reply is not saved. "
                    f"Call the write_file tool now to save the complete content of {expect}.")
        except Exception as e:  # API errors after all retries: stop cleanly with a report
            detail = ""
            response = getattr(e, "response", None)
            if response is not None:  # some providers put the real reason only in the body
                detail = " | " + response.text[:800]
            raise StageFailed(f"Stage '{name}' stopped by an API error: {e}{detail}") from e
        result = StageResult(name, role.title, round(time.time() - start, 1),
                             agent.stats["steps"], agent.stats["tool_calls"],
                             agent.stats["tokens"], summary.strip())
        self.stages.append(result)
        self.on_event("stage_end", {"result": result})
        return result

    def missing(self, expect: str) -> bool:
        if "*" in expect:
            return not any(self.root.glob(expect))
        p = self.root / expect
        return not p.is_file() or not p.read_text(encoding="utf-8").strip()

    # ---------- rollback for the debug loop ----------
    def snapshot(self) -> dict[Path, bytes]:
        """Copy of every file in src/ and tests/ (the files the debugger may change)."""
        files = {}
        for folder in ("src", "tests"):
            for f in (self.root / folder).rglob("*"):
                if f.is_file() and "__pycache__" not in f.parts:
                    files[f] = f.read_bytes()
        return files

    def restore(self, saved: dict[Path, bytes]) -> None:
        """Put src/ and tests/ back exactly as they were in the snapshot."""
        for f in set(self.snapshot()) - set(saved):
            f.unlink()  # a file the debugger created
        for f, data in saved.items():
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(data)

    def require(self, path: str, stage: str) -> None:
        """Quality gate: a stage must actually produce its file before we move on."""
        p = self.root / path
        if not p.is_file() or not p.read_text(encoding="utf-8").strip():
            raise StageFailed(f"Stage '{stage}' did not produce {path}.")

    def run_tests(self, label: str) -> TestRun:
        """Run pytest ourselves; this, not the AI's opinion, decides pass or fail."""
        # Remove Python's cached .pyc files: after a quick edit or an undo they can be stale,
        # and then the tests would run old code.
        for cache in self.root.rglob("__pycache__"):
            shutil.rmtree(cache, ignore_errors=True)
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        try:
            r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"],
                               cwd=self.root, capture_output=True, text=True, timeout=180,
                               encoding="utf-8", errors="replace", env=env)
            out = r.stdout + r.stderr
            code = r.returncode
        except subprocess.TimeoutExpired:
            out, code = "Test run timed out after 180 seconds.", 1
        passed = int(m.group(1)) if (m := re.search(r"(\d+) passed", out)) else 0
        failed = sum(int(n) for n in re.findall(r"(\d+) (?:failed|error)", out))
        # exit code 0 = all passed; 5 = no tests collected (counts as a failure)
        run = TestRun(label, passed, failed, ok=(code == 0 and passed > 0),
                      output=out[-MAX_TEST_OUTPUT:])
        self.test_runs.append(run)
        self.on_event("tests", {"run": run})
        return run

    def human_review(self, stage_name: str, role: Role, path: str) -> None:
        """Let a person approve a document, or send feedback for the agent to revise it."""
        if not self.review:
            return
        while True:
            feedback = self.review(stage_name, self.root / path).strip()
            if not feedback:
                return
            self.run_stage(f"{stage_name} (revision)", role,
                           f"Revise {path} using this feedback from the customer:\n{feedback}\n"
                           f"Read the current {path} first and keep what is still correct.")

    # ---------------- the lifecycle ----------------
    def run(self, idea: str) -> bool:
        self.idea = idea
        self.scaffold()

        r = self.run_stage("1. Requirements", ANALYST,
                           f"The customer's idea:\n\n{idea}\n\nWrite docs/requirements.md.",
                           expect="docs/requirements.md")
        self.require("docs/requirements.md", "requirements")
        self.human_review("1. Requirements", ANALYST, "docs/requirements.md")

        self.run_stage("2. Design", ARCHITECT,
                       f"The customer's idea: {idea}\n\nThe analyst said:\n{r.summary}\n\n"
                       "Read docs/requirements.md and write docs/design.md.",
                       expect="docs/design.md")
        self.require("docs/design.md", "design")
        self.human_review("2. Design", ARCHITECT, "docs/design.md")

        self.run_stage("3. Code", DEVELOPER,
                       "Read docs/requirements.md and docs/design.md, then implement the program in src/.",
                       expect="src/*.py")
        if self.missing("src/*.py"):
            raise StageFailed("Stage 'code' did not create any .py files in src/.")

        self.run_stage("4. Tests", TESTER,
                       "Read docs/requirements.md, docs/design.md and the code in src/, "
                       "then write and run pytest tests in tests/.",
                       expect="tests/test_*.py")

        run = self.run_tests("after testing")
        fix_round = 0
        note = ""
        while not run.ok and fix_round < self.max_fix_rounds:
            fix_round += 1
            saved = self.snapshot()  # so a "fix" that makes things worse can be undone
            self.run_stage(f"5. Debug (round {fix_round})", DEBUGGER,
                           f"{note}These tests are failing ({run.failed} failed, {run.passed} passed). "
                           f"pytest output:\n\n{run.output}\n\nFind and fix the root cause.")
            new = self.run_tests(f"after debug round {fix_round}")
            if is_worse(new, run):
                self.restore(saved)
                self.on_event("rolled_back", {"round": fix_round, "before": run, "after": new})
                self.test_runs.append(TestRun(f"round {fix_round} undone (made it worse)",
                                              run.passed, run.failed, run.ok, run.output))
                note = (f"Note: the previous fix attempt made things worse ({new.passed} passed, "
                        f"{new.failed} failed) and was undone. Try a different, smaller fix.\n\n")
            else:
                run, note = new, ""

        self.run_stage("6. Documentation", DOCUMENTER,
                       "The program is finished. Read docs/, src/ and tests/, then write README.md.",
                       expect="README.md")

        from .report import write_report  # local import keeps modules independent
        write_report(self)
        return run.ok
