"""Quick API check: which kind of request does the provider reject?  Run: python check_api.py"""
import json

from agent.config import load_config
from agent.tools import TOOL_SCHEMAS
from openai import OpenAI

cfg = load_config()
client = OpenAI(api_key=cfg.api_key, base_url=cfg.base_url, max_retries=0)
print("provider:", cfg.provider, "| model:", cfg.model, "| max_tokens:", cfg.max_output_tokens)

msgs = [{"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "List the files, then say done."}]

tests = {
    "1 plain chat": dict(messages=msgs),
    "2 chat + temperature": dict(messages=msgs, temperature=0.2),
    "3 chat + max_tokens": dict(messages=msgs, max_tokens=cfg.max_output_tokens),
    "4 chat + tools": dict(messages=msgs, tools=TOOL_SCHEMAS),
    "5 everything (like the factory)": dict(messages=msgs, tools=TOOL_SCHEMAS, temperature=0.2,
                                            max_tokens=cfg.max_output_tokens),
}
for name, kw in tests.items():
    try:
        r = client.chat.completions.create(model=cfg.model, **kw)
        m = r.choices[0].message
        calls = [c.model_dump(exclude_none=True) for c in (m.tool_calls or [])]
        print(f"OK    {name}: text={str(m.content)[:60]!r} tool_calls={json.dumps(calls)[:200]}")
    except Exception as e:
        resp = getattr(e, "response", None)
        body = resp.text[:600] if resp is not None else ""
        print(f"FAIL  {name}: {e}\n      body: {body}")
