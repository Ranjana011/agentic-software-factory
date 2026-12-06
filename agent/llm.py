"""Thin wrapper around the LLM API.

The rest of the agent never touches the provider SDK directly: it only sees
`LLMReply`. That makes it easy to swap providers or plug in a fake LLM for tests.
"""
import re
import time
from dataclasses import dataclass, field


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: str  # raw JSON string, exactly as the model produced it
    # The full tool call as the API sent it. Gemini adds a hidden "thought signature"
    # that must be sent back unchanged in the history, so we keep the original.
    raw: dict | None = None


@dataclass
class LLMReply:
    content: str | None
    tool_calls: list[ToolCall] = field(default_factory=list)
    tokens: int = 0  # total tokens used by this call (0 if unknown)

    def to_message(self) -> dict:
        """Convert to the assistant message format stored in conversation history."""
        msg = {"role": "assistant", "content": self.content or ""}
        if self.tool_calls:
            msg["tool_calls"] = []
            for c in self.tool_calls:
                call = dict(c.raw) if c.raw else {"id": c.id, "type": "function"}
                call["function"] = {"name": c.name, "arguments": c.arguments}
                msg["tool_calls"].append(call)
        return msg


class LLMClient:
    def __init__(self, api_key: str, model: str, base_url: str | None = None,
                 max_output_tokens: int = 3000):
        from openai import OpenAI  # imported here so tests don't need the package
        # max_retries: the SDK waits and retries on rate-limit (429) and server
        # errors, which matters when many agents share one free-tier key.
        self.client = OpenAI(api_key=api_key, base_url=base_url, max_retries=6)
        self.model = model
        self.max_output_tokens = max_output_tokens
        self.sleep = time.sleep  # replaced in tests

    def chat(self, messages: list[dict], tools: list[dict]) -> LLMReply:
        extra: list[dict] = []
        waits = 0
        attempt = 0
        while True:
            try:
                resp = self.client.chat.completions.create(
                    model=self.model, messages=messages + extra, tools=tools,
                    temperature=0.2 if attempt == 0 else 0.5,
                    max_tokens=self.max_output_tokens,
                )
                break
            except Exception as e:
                # Per-minute limits (429) and busy servers (503): wait as long as the
                # provider asks, then try again. Long waits (e.g. a daily limit) stop.
                wait = retry_wait(e)
                if wait is not None and waits < MAX_WAITS:
                    waits += 1
                    print(f"     ⏳ API limit or busy server; waiting {wait:.0f}s and retrying "
                          f"({waits}/{MAX_WAITS})")
                    self.sleep(wait)
                    continue
                # Groq returns 400 "Failed to parse tool call arguments as JSON" or
                # "Parsing failed ... failed_generation" when the model's output is malformed
                # (common with long file contents). Retry with a hint.
                if not is_bad_tool_call(e) or attempt >= TOOL_JSON_RETRIES:
                    raise
                attempt += 1
                extra = [{"role": "user", "content": TOOL_JSON_HINT}]
        m = resp.choices[0].message
        calls = [ToolCall(c.id, c.function.name, c.function.arguments or "{}",
                          raw=c.model_dump(exclude_none=True))
                 for c in (m.tool_calls or [])]
        tokens = getattr(resp.usage, "total_tokens", 0) if resp.usage else 0
        return LLMReply(content=m.content, tool_calls=calls, tokens=tokens or 0)


TOOL_JSON_RETRIES = 3
MAX_WAITS = 10       # how many times we wait for rate limits / busy servers per request
MAX_WAIT_SECONDS = 90


def retry_wait(e: Exception) -> float | None:
    """Seconds to wait before retrying, or None if this error should not be retried."""
    status = getattr(e, "status_code", None)
    if status not in (429, 503):
        return None
    text = str(e)
    response = getattr(e, "response", None)
    if response is not None:
        text += " " + response.text
    m = re.search(r"(?:retry|try again) in (?:(\d+)m)?([\d.]+)s", text)
    wait = (int(m.group(1) or 0) * 60 + float(m.group(2)) + 1) if m else 20.0
    return wait if wait <= MAX_WAIT_SECONDS else None
TOOL_JSON_HINT = (
    "Your last tool call was rejected because its arguments were not valid JSON. "
    "Try again. Escape quotes, backslashes and newlines inside strings correctly. "
    "If a file is long, split the program into smaller files and write them one at a time."
)


BAD_OUTPUT_SIGNS = ("tool call", "failed_generation", "parsing failed", "could not be parsed")


def is_bad_tool_call(e: Exception) -> bool:
    """True for Groq's 400 errors meaning 'the model's own output was malformed'.
    Retrying usually works, because the model writes a different reply next time."""
    msg = str(e).lower()
    return getattr(e, "status_code", None) == 400 and any(s in msg for s in BAD_OUTPUT_SIGNS)
