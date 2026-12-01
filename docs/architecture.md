# Architecture

## Overview

```
                 idea (one line of English)
                            │
                            ▼
┌──────────────────── Orchestrator (factory/pipeline.py, plain Python) ────────────────────┐
│                                                                                          │
│  1 Requirements Analyst ──► docs/requirements.md   ── gate: file exists ── (human review)│
│  2 Software Architect   ──► docs/design.md         ── gate: file exists ── (human review)│
│  3 Developer            ──► src/*.py               ── gate: code exists                  │
│  4 QA Tester            ──► tests/test_*.py                                              │
│                                │                                                         │
│                   orchestrator runs pytest ◄────────────┐                                │
│                       │ pass          │ fail            │                                │
│                       │               ▼                 │                                │
│                       │      5 Debugger (≤ 3 rounds) ───┘ ──► fixes + docs/bugfix_log.md │
│                       ▼                                                                  │
│  6 Technical Writer     ──► README.md                                                    │
│                                                                                          │
│  report.py ──► FACTORY_REPORT.md                                                         │
└──────────────────────────────────────────────────────────────────────────────────────────┘
      every role = Agent (agent/loop.py) + its own prompt, tools and write scope
                      ▲                                   │
                      │ LLM client (agent/llm.py)         ▼ Toolbox (agent/tools.py)
                  Groq API                          output/<project>/ (sandbox)
```

## Design decisions

| Decision | Why |
| --- | --- |
| Reuse the Project 1 agent for every role | One well-tested loop; roles differ only by prompt, tools and permissions |
| Sequential pipeline (waterfall with a feedback loop) | Mirrors the SDLC; each stage depends on the previous stage's output |
| Hand-over through files, not agent-to-agent chat | Documents are inspectable, reviewable by humans, and keep each agent's context small |
| Fresh conversation for each agent | Avoids one huge context; each agent sees only what it needs |
| Write scopes enforced by the toolbox | Separation of duties: the tester cannot "fix" code to pass its own tests; the analyst cannot write code |
| Orchestrator runs pytest itself | Trust but verify: success is measured, not claimed by the model |
| Quality gates after each stage | Stops early with a clear message instead of building on a missing document |
| Debug loop capped at 3 rounds | Prevents endless, costly loops |
| Safe-command policy instead of approving every command | A long autonomous run cannot ask the user 30 times; risky commands still need approval |
| Standard library only, fixed folder layout, `conftest.py` scaffold | Makes generated projects predictable and runnable without installs |
| SDK retries on rate limits | Many agents share one free-tier key |

## Limitations and future work

- Run independent work in parallel (e.g. tests and docs).
- A code-review agent between coding and testing.
- Support web apps and other languages.
- Resume a run from the last completed stage.
