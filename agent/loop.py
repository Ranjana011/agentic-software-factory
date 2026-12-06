"""The heart of the project: the agent loop.

    user task -> [ LLM thinks -> calls tools -> sees results ] x N -> final answer

The loop keeps going while the model asks for tools, and stops when it
answers in plain text (or when it hits the step limit).

Project 2 additions: each Agent can have its own system prompt (its "role")
and its own subset of tools, and it counts steps, tool calls and tokens so the
factory can report what every agent did.
"""
import json
from typing import Callable

from .prompts import SYSTEM_PROMPT
from .tools import TOOL_SCHEMAS, Toolbox


class Agent:
    def __init__(self, llm, toolbox: Toolbox, max_steps: int = 25,
                 on_event: Callable[[str, dict], None] | None = None,
                 system_prompt: str = SYSTEM_PROMPT,
                 tool_names: list[str] | None = None,
                 context_tokens: int | None = None):
        self.llm = llm
        self.toolbox = toolbox
        self.max_steps = max_steps
        self.on_event = on_event or (lambda kind, data: None)
        self.messages: list[dict] = [{"role": "system", "content": system_prompt}]
        # Only show the model the tools this agent is allowed to use.
        allowed = set(tool_names) if tool_names else None
        self.schemas = [s for s in TOOL_SCHEMAS
                        if allowed is None or s["function"]["name"] in allowed]
        self.tool_names = {s["function"]["name"] for s in self.schemas}
        self.stats = {"steps": 0, "tool_calls": 0, "tokens": 0}
        self.reads: dict[str, int] = {}  # how often each file was read (loop breaker)
        self.context_tokens = context_tokens  # None = never shorten the history

    def ask(self, task: str) -> str:
        self.messages.append({"role": "user", "content": task})
        self.toolbox.start_task()  # new task -> fresh backups for /undo

        for step in range(1, self.max_steps + 1):
            self.compact()
            reply = self.chat_with_shrinking()
            self.stats["steps"] += 1
            self.stats["tokens"] += reply.tokens
            self.messages.append(reply.to_message())

            if not reply.tool_calls:  # no tools requested -> model is done
                return reply.content or ""

            if reply.content:
                self.on_event("thought", {"text": reply.content})

            for call in reply.tool_calls:
                self.stats["tool_calls"] += 1
                try:
                    args = json.loads(call.arguments or "{}")
                except json.JSONDecodeError:
                    args, result = None, "Error: arguments were not valid JSON."
                if args is not None:
                    self.on_event("tool_call", {"step": step, "name": call.name, "args": args})
                    if call.name not in self.tool_names:
                        result = f"Error: tool '{call.name}' is not available to you."
                    elif self.reading_in_circles(call.name, args):
                        result = ("You have already read this file twice. Stop reading and do your "
                                  "task now: write your file with write_file.")
                    else:
                        result = self.toolbox.run(call.name, args)
                self.on_event("tool_result", {"name": call.name, "result": result})
                # The tool result goes back into history so the model can see it.
                self.messages.append({"role": "tool", "tool_call_id": call.id, "content": result})

        return f"Stopped after {self.max_steps} steps without finishing. Try a smaller task."

    def reading_in_circles(self, name: str, args: dict) -> bool:
        """Weaker models sometimes read the same files again and again without acting.
        After 2 reads of the same file, further reads are refused with a nudge to act.
        A file that was written in the meantime may be read again."""
        if name in ("write_file", "edit_file"):
            self.reads.pop(str(args.get("path")), None)
            return False
        if name != "read_file":
            return False
        key = str(args.get("path"))
        self.reads[key] = self.reads.get(key, 0) + 1
        return self.reads[key] > 2

    # ---------- keeping the conversation small ----------
    def chat_with_shrinking(self):
        """Call the model. If the provider says the request is too large (error 413),
        shorten the history more and try again, up to 3 times."""
        for attempt in range(4):
            try:
                return self.llm.chat(self.messages, self.schemas)
            except Exception as e:
                if getattr(e, "status_code", None) != 413 or attempt == 3:
                    raise
                # aim well below the size that was just rejected
                self.context_tokens = int(min(self.context_tokens or 10**9, self.size()) * 0.6)
                self.compact(keep_last=1)

    def size(self) -> int:
        """Rough token count. Code has more tokens per character than prose, so we
        count about 3 characters per token to stay on the safe side."""
        return len(json.dumps(self.messages)) // 3 + len(json.dumps(self.schemas)) // 3

    def compact(self, keep_last: int = 3) -> None:
        """If the history is over budget, shorten OLD tool outputs and OLD file contents
        the agent already wrote. The model has already used them, and the real files are
        still on disk, so it can read them again if needed. The system prompt, the task
        and the last few messages are never shortened."""
        if not self.context_tokens or self.size() <= self.context_tokens:
            return
        for m in self.messages[2:-keep_last]:
            if m["role"] == "tool" and len(m["content"]) > 400:
                m["content"] = m["content"][:300] + "\n...[older output shortened to save space]"
            for call in m.get("tool_calls", []):
                fn = call["function"]
                if len(fn["arguments"]) > 400:
                    try:
                        args = json.loads(fn["arguments"])
                    except json.JSONDecodeError:
                        continue
                    for k, v in args.items():
                        if isinstance(v, str) and len(v) > 200:
                            args[k] = v[:150] + f"...[{len(v)} chars, shortened]"
                    fn["arguments"] = json.dumps(args)
            if self.size() <= self.context_tokens:
                return

    def reset(self) -> None:
        self.messages = self.messages[:1]
