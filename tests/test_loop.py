"""Tests the agent loop with a scripted fake LLM, so no API key is needed."""
import json

from agent.llm import LLMReply, ToolCall
from agent.loop import Agent
from agent.tools import Toolbox


class FakeLLM:
    def __init__(self, replies):
        self.replies = list(replies)
        self.seen = []

    def chat(self, messages, tools):
        self.seen.append(list(messages))
        return self.replies.pop(0)


def call(i, name, **args):
    return ToolCall(id=f"c{i}", name=name, arguments=json.dumps(args))


def test_agent_uses_tools_then_answers(tmp_path):
    llm = FakeLLM([
        LLMReply("I'll create the file.", [call(1, "write_file", path="add.py",
                                                    content="print(2 + 3)\n")]),
        LLMReply(None, [call(2, "run_shell", command="python3 add.py")]),
        LLMReply("Done: add.py prints 5."),
    ])
    agent = Agent(llm, Toolbox(tmp_path, confirm=lambda c: True))
    assert agent.ask("make add.py") == "Done: add.py prints 5."
    assert (tmp_path / "add.py").exists()
    # the shell output (5) was fed back to the model before its final answer
    last_tool_msg = llm.seen[-1][-1]
    assert last_tool_msg["role"] == "tool" and "5" in last_tool_msg["content"]


def test_step_limit(tmp_path):
    looping = [LLMReply(None, [call(i, "list_files")]) for i in range(5)]
    agent = Agent(FakeLLM(looping), Toolbox(tmp_path), max_steps=3)
    assert "Stopped after 3 steps" in agent.ask("loop forever")


def test_bad_json_arguments_reported(tmp_path):
    llm = FakeLLM([
        LLMReply(None, [ToolCall("c1", "read_file", "{not json")]),
        LLMReply("ok"),
    ])
    agent = Agent(llm, Toolbox(tmp_path))
    agent.ask("x")
    assert "not valid JSON" in llm.seen[-1][-1]["content"]


class BadToolJSON(Exception):
    status_code = 400

    def __str__(self):
        return "Error code: 400 - Failed to parse tool call arguments as JSON"


def test_llm_client_retries_bad_tool_json():
    from types import SimpleNamespace as NS
    from agent.llm import LLMClient, TOOL_JSON_HINT

    sent = []
    ok = NS(choices=[NS(message=NS(content="done", tool_calls=None))], usage=None)

    def create(**kw):
        sent.append(kw["messages"])
        if len(sent) < 3:
            raise BadToolJSON()
        return ok

    llm = object.__new__(LLMClient)  # skip the real API client
    llm.model, llm.max_output_tokens, llm.sleep = "m", 3000, lambda s: None
    llm.client = NS(chat=NS(completions=NS(create=create)))
    assert llm.chat([{"role": "user", "content": "hi"}], []).content == "done"
    assert len(sent) == 3 and sent[-1][-1]["content"] == TOOL_JSON_HINT


def test_compact_shortens_old_history_but_keeps_recent(tmp_path):
    big = "x" * 20000
    llm = FakeLLM([
        LLMReply(None, [call(1, "write_file", path="a.py", content=big)]),
        LLMReply(None, [call(2, "read_file", path="a.py")]),
        LLMReply(None, [call(3, "list_files")]),
        LLMReply("done"),
    ])
    agent = Agent(llm, Toolbox(tmp_path), context_tokens=3000)
    assert agent.ask("go") == "done"
    assert (tmp_path / "a.py").read_text() == big           # the real file is untouched
    last_request = llm.seen[-1]
    assert len(json.dumps(last_request)) // 4 < 3000 + 1000  # history was shortened
    assert last_request[1]["content"] == "go"                # the task is kept


def test_groq_parsing_failed_counts_as_bad_output():
    from agent.llm import is_bad_tool_call

    class E(Exception):
        status_code = 400
    assert is_bad_tool_call(E("Error code: 400 - Parsing failed. The model generated output "
                              "that could not be parsed. See 'failed_generation'"))
    assert not is_bad_tool_call(E("Error code: 400 - invalid model"))


def test_tool_call_extras_are_sent_back_unchanged():
    raw = {"id": "c1", "type": "function", "function": {"name": "list_files", "arguments": "{}"},
           "extra_content": {"google": {"thought_signature": "abc"}}}
    msg = LLMReply(None, [ToolCall("c1", "list_files", "{}", raw=raw)]).to_message()
    assert msg["tool_calls"][0]["extra_content"]["google"]["thought_signature"] == "abc"


class Limited(Exception):
    def __init__(self, status, msg):
        self.status_code, self.msg = status, msg

    def __str__(self):
        return self.msg


def test_rate_limit_waits_then_retries():
    from types import SimpleNamespace as NS
    from agent.llm import LLMClient, retry_wait

    assert retry_wait(Limited(429, "per minute... Please retry in 5.58s.")) == 6.58
    assert retry_wait(Limited(503, "high demand")) == 20.0
    assert retry_wait(Limited(429, "tokens per day. Please try again in 28m7.3s.")) is None
    assert retry_wait(Limited(400, "bad")) is None

    calls, slept = [], []
    ok = NS(choices=[NS(message=NS(content="done", tool_calls=None))], usage=None)

    def create(**kw):
        calls.append(1)
        if len(calls) < 3:
            raise Limited(429, "Please retry in 2s.")
        return ok

    llm = object.__new__(LLMClient)
    llm.model, llm.max_output_tokens, llm.sleep = "m", 3000, slept.append
    llm.client = NS(chat=NS(completions=NS(create=create)))
    assert llm.chat([], []).content == "done"
    assert slept == [3.0, 3.0]


def test_request_too_large_shrinks_history_and_retries(tmp_path):
    class TooLarge(Exception):
        status_code = 413

    class Picky:
        """Rejects any request whose history is longer than 6,000 characters."""
        def __init__(self):
            self.replies = [LLMReply(None, [call(1, "write_file", path="a.py", content="x" * 20000)]),
                            LLMReply("done")]

        def chat(self, messages, tools):
            if len(json.dumps(messages)) > 6000:
                raise TooLarge("Request too large")
            return self.replies.pop(0)

    agent = Agent(Picky(), Toolbox(tmp_path), context_tokens=100000)
    assert agent.ask("go") == "done"


def test_reading_the_same_file_in_circles_is_stopped(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\n")
    reads = [LLMReply(None, [call(i, "read_file", path="a.py")]) for i in range(3)]
    llm = FakeLLM(reads + [LLMReply(None, [call(9, "write_file", path="t.py", content="ok")]),
                           LLMReply("done")])
    agent = Agent(llm, Toolbox(tmp_path))
    assert agent.ask("go") == "done"
    third_read_result = llm.seen[3][-1]["content"]
    assert "already read this file twice" in third_read_result
