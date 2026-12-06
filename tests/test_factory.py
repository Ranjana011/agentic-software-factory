"""Tests for the factory, using a scripted fake team (no API key needed)."""
import json

import pytest

from agent.llm import LLMReply, ToolCall
from agent.loop import Agent
from agent.tools import Toolbox
from factory.pipeline import Factory, StageFailed
from factory.safety import is_safe, make_confirm

BUGGY = "def add(a, b):\n    return a - b  # bug on purpose\n"
FIXED_OLD, FIXED_NEW = "return a - b  # bug on purpose", "return a + b"
TEST = "from calc import add\n\n\ndef test_ac1_add():\n    assert add(2, 3) == 5\n"


def write(i, path, content):
    return ToolCall(f"c{i}", "write_file", json.dumps({"path": path, "content": content}))


class FakeTeam:
    """Plays every role. It picks the scripted replies by reading the system prompt."""

    def __init__(self, script):
        self.script = {k: list(v) for k, v in script.items()}
        self.calls = []

    def chat(self, messages, tools):
        system = messages[0]["content"]
        role = next(k for k in self.script if f"You are the {k}" in system)
        self.calls.append((role, [t["function"]["name"] for t in tools]))
        return self.script[role].pop(0)


def happy_script():
    return {
        "Requirements Analyst": [
            LLMReply(None, [write(1, "docs/requirements.md", "FR-1 add two numbers\nAC-1 add(2,3)=5")]),
            LLMReply("Requirements written.", tokens=10)],
        "Software Architect": [
            LLMReply(None, [write(2, "docs/design.md", "src/calc.py: add(a, b) -> int")]),
            LLMReply("Design written.")],
        "Developer": [
            LLMReply(None, [write(3, "src/calc.py", BUGGY)]),
            LLMReply("Code written.")],
        "QA Tester": [
            LLMReply(None, [write(4, "tests/test_calc.py", TEST)]),
            LLMReply("Tests written; test_ac1_add fails, add() looks wrong.")],
        "Debugger": [
            LLMReply(None, [ToolCall("c5", "edit_file", json.dumps(
                {"path": "src/calc.py", "old": FIXED_OLD, "new": FIXED_NEW}))]),
            LLMReply("Fixed add(): it subtracted instead of adding.")],
        "Technical Writer": [
            LLMReply(None, [write(6, "README.md", "# Calc\nRun the tests with pytest.")]),
            LLMReply("README written.")],
    }


def test_full_lifecycle_finds_and_fixes_bug(tmp_path):
    team = FakeTeam(happy_script())
    f = Factory(team, tmp_path / "calc", confirm=lambda c: True)
    assert f.run("A calculator that adds numbers") is True

    names = [s.name for s in f.stages]
    assert names == ["1. Requirements", "2. Design", "3. Code", "4. Tests",
                     "5. Debug (round 1)", "6. Documentation"]
    # the orchestrator's own test runs: failed first, passed after debugging
    assert [t.ok for t in f.test_runs] == [False, True]
    assert (tmp_path / "calc/src/calc.py").read_text().count("a + b") == 1
    report = (tmp_path / "calc/FACTORY_REPORT.md").read_text()
    assert "SUCCESS: all 1 tests pass" in report and "Debugger" in report


def test_no_debug_stage_when_tests_pass(tmp_path):
    script = happy_script()
    script["Developer"][0] = LLMReply(None, [write(3, "src/calc.py", "def add(a, b):\n    return a + b\n")])
    del script["Debugger"]
    f = Factory(FakeTeam(script), tmp_path / "p", confirm=lambda c: True)
    assert f.run("calc") is True
    assert not any("Debug" in s.name for s in f.stages)


def test_each_role_only_sees_its_own_tools(tmp_path):
    team = FakeTeam(happy_script())
    Factory(team, tmp_path / "p", confirm=lambda c: True).run("calc")
    tools = dict(team.calls)
    assert "run_shell" not in tools["Requirements Analyst"]
    assert "run_shell" not in tools["Software Architect"]
    assert "run_shell" in tools["QA Tester"]


def test_quality_gate_stops_when_document_missing(tmp_path):
    # never saves the file, even after the 2 reminders
    script = {"Requirements Analyst": [LLMReply("I forgot to write the file.")] * 3}
    f = Factory(FakeTeam(script), tmp_path / "p", confirm=lambda c: True)
    with pytest.raises(StageFailed, match="requirements.md"):
        f.run("anything")


def test_write_scope_blocks_tester_from_changing_code(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src/calc.py").write_text(BUGGY)
    tb = Toolbox(tmp_path, write_scope=["tests"])
    result = tb.run("edit_file", {"path": "src/calc.py", "old": FIXED_OLD, "new": FIXED_NEW})
    assert "may not write" in result
    assert "tests" in tb.run("write_file", {"path": "tests/test_x.py", "content": "x = 1"})


def test_agent_refuses_tool_outside_its_role(tmp_path):
    llm = FakeTeam({"Analyst": [LLMReply(None, [ToolCall("c1", "run_shell", '{"command": "dir"}')]),
                                LLMReply("ok")]})
    agent = Agent(llm, Toolbox(tmp_path, confirm=lambda c: True),
                  system_prompt="You are the Analyst", tool_names=["read_file"])
    agent.ask("x")
    assert "not available to you" in agent.messages[-2]["content"]


@pytest.mark.parametrize("cmd,safe", [
    ("python -m pytest -q", True),
    ("python src/main.py add milk", True),
    ("python x.py && del *.*", False),
    ("rm -rf /", False),
    ("python a.py > out.txt", False),
])
def test_shell_safety_policy(cmd, safe):
    assert is_safe(cmd) is safe
    assert make_confirm("auto")(cmd) is safe
    assert make_confirm("ask", ask=lambda q: "n")(cmd) is safe
    assert make_confirm("yes")(cmd) is True


def test_human_review_feedback_triggers_revision(tmp_path):
    script = happy_script()
    script["Requirements Analyst"] += [
        LLMReply(None, [write(9, "docs/requirements.md", "FR-1 add\nFR-2 also subtract\nAC-1 add(2,3)=5")]),
        LLMReply("Revised.")]
    answers = iter(["Please also support subtraction", "", ""])  # feedback, then approve x2
    f = Factory(FakeTeam(script), tmp_path / "p", confirm=lambda c: True,
                review=lambda stage, path: next(answers))
    f.run("calc")
    assert "1. Requirements (revision)" in [s.name for s in f.stages]
    assert "subtract" in (tmp_path / "p/docs/requirements.md").read_text()


def test_agent_that_forgets_to_save_is_reminded(tmp_path):
    script = happy_script()
    # The architect first answers with the design as plain text (the real bug we saw),
    # then saves it after the orchestrator's reminder.
    script["Software Architect"] = [
        LLMReply("**docs/design.md**\n\nsrc/calc.py: add(a, b) -> int"),
        LLMReply(None, [write(2, "docs/design.md", "src/calc.py: add(a, b) -> int")]),
        LLMReply("Design saved.")]
    f = Factory(FakeTeam(script), tmp_path / "p", confirm=lambda c: True)
    assert f.run("calc") is True
    assert (tmp_path / "p/docs/design.md").is_file()


def test_api_error_stops_cleanly(tmp_path):
    class Broken:
        def chat(self, messages, tools):
            raise RuntimeError("Error code: 400 - Failed to parse tool call arguments as JSON")
    with pytest.raises(StageFailed, match="API error"):
        Factory(Broken(), tmp_path / "p", confirm=lambda c: True).run("x")


def test_resume_skips_finished_stages(tmp_path):
    proj = tmp_path / "p"
    (proj / "docs").mkdir(parents=True)
    (proj / "src").mkdir()
    (proj / "docs/requirements.md").write_text("FR-1 add")
    (proj / "docs/design.md").write_text("src/calc.py: add")
    (proj / "src/calc.py").write_text("def add(a, b):\n    return a + b\n")
    script = happy_script()
    for done in ("Requirements Analyst", "Software Architect", "Developer", "Debugger"):
        del script[done]  # these agents must not be called at all
    f = Factory(FakeTeam(script), proj, confirm=lambda c: True, resume=True)
    assert f.run("calc") is True
    skipped = [s.name for s in f.stages if s.summary.startswith("Skipped")]
    assert skipped == ["1. Requirements", "2. Design", "3. Code"]


def test_debug_round_that_makes_things_worse_is_undone(tmp_path):
    script = happy_script()
    two_tests = TEST + "\n\ndef test_ac2_add_zero():\n    assert add(4, 0) == 4\n"
    script["QA Tester"][0] = LLMReply(None, [write(4, "tests/test_calc.py", two_tests)])
    broken = "def add(a, b):\n    return a * b\n"  # breaks the test that used to pass
    script["Debugger"] = [
        LLMReply(None, [write(5, "src/calc.py", broken)]), LLMReply("Tried a fix."),
        LLMReply(None, [ToolCall("c6", "edit_file", json.dumps(
            {"path": "src/calc.py", "old": FIXED_OLD, "new": FIXED_NEW}))]), LLMReply("Fixed."),
    ]
    team = FakeTeam(script)
    f = Factory(team, tmp_path / "p", confirm=lambda c: True)
    assert f.run("calc") is True
    labels = [t.label for t in f.test_runs]
    assert "round 1 undone (made it worse)" in labels
    # round 2 started from the restored code (the original bug), not the broken version
    assert "a + b" in (tmp_path / "p/src/calc.py").read_text()
