# Agentic Software Factory 🏭

A team of AI agents that builds a small Python program **end to end** from a one-line idea.
Each agent handles one stage of the software development lifecycle (SDLC):
requirements → design → coding → testing → debugging → documentation.

> Project 2: *Build an Agentic Software Factory*. It extends the coding agent from
> Project 1 ([mini-coding-agent](https://github.com/Ranjana011/mini-coding-agent)).

```
you › python -m factory.main "A command-line to-do list that saves tasks to a JSON file"

=== 1. Requirements · Requirements Analyst ===     → docs/requirements.md
=== 2. Design · Software Architect ===              → docs/design.md
=== 3. Code · Developer ===                         → src/*.py
=== 4. Tests · QA Tester ===                        → tests/test_*.py
  🧪 Tests after testing: 9 passed, 2 failed
=== 5. Debug (round 1) · Debugger ===               → fixes src/, docs/bugfix_log.md
  🧪 Tests after debug round 1: 11 passed, 0 failed
=== 6. Documentation · Technical Writer ===         → README.md
✅ Finished: all tests pass                          → FACTORY_REPORT.md
```

## The team

| Stage | Agent | Can use tools | May write to | Produces |
| --- | --- | --- | --- | --- |
| 1 | Requirements Analyst | read, write | `docs/requirements.md` | Functional requirements (FR) + testable acceptance criteria (AC) |
| 2 | Software Architect | read, write | `docs/design.md` | File layout, function signatures, data model, test plan |
| 3 | Developer | read, write, shell | `src/` | The program |
| 4 | QA Tester | read, write, shell | `tests/` | pytest tests, one or more per AC |
| 5 | Debugger (only if tests fail, max 3 rounds) | read, write, shell | `src/`, `tests/`, `docs/bugfix_log.md` | Fixes + bug log |
| 6 | Technical Writer | read, write, shell | `README.md` | User documentation |

Every agent is the **same agent loop from Project 1** with a different system prompt,
a different set of tools, and a different **write scope**, which the toolbox enforces.
For example, the tester physically cannot edit the code it is testing.

## How it works

- **Hand-over through files.** Agents never chat with each other. Each one reads the documents
  the previous stages wrote, the way a real team hands over a spec, then a design, then code.
- **Fresh memory per agent.** Each stage starts a new conversation, so prompts stay small and
  every agent focuses on its own job.
- **The orchestrator is plain Python, not AI.** It runs the stages in order, checks that each
  stage really produced its file (quality gates), and **runs pytest itself**. "All tests pass"
  is a measured fact, not the model's claim.
- **Test → debug loop.** If tests fail, the debugger gets the real pytest output and fixes the
  root cause; the orchestrator re-runs the tests; at most 3 rounds.
- **Human in the loop (optional).** With `--review` you approve the requirements and design,
  or type feedback and the agent revises the document.
- **Safety.** File access stays inside the project folder; simple `python`/`pytest` commands run
  automatically, anything else (or anything with `;`, `&&`, `|`, `>`) needs your approval.
- **Report.** Every run writes `FACTORY_REPORT.md`: time, tool calls and tokens per agent,
  and the full test history.

See [docs/architecture.md](docs/architecture.md) for the diagram and design decisions.

## Setup

```bash
git clone https://github.com/Ranjana011/agentic-software-factory.git
cd agentic-software-factory
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env            # macOS/Linux: cp .env.example .env
```

Put your free Groq API key (https://console.groq.com/keys) in `.env`.

## Usage

```bash
python -m factory.main "A command-line to-do list that saves tasks to a JSON file"
python -m factory.main "A unit converter for km/miles and kg/pounds" --name converter
python -m factory.main "A password strength checker" --review      # you approve docs
python -m factory.main "A quiz game with 5 questions" --shell auto  # never ask, safe cmds only
python -m factory.main "A quiz game with 5 questions" --name quiz --resume  # continue a stopped run
```

If a run stops (for example when the free API's daily limit is reached), run the same command
again with `--resume`: finished stages are skipped and the run continues where it stopped.

The generated project appears in `output/<name>/`. Try it:

```bash
cd output/to-do-list
python -m pytest -q
python src/main.py --help
```

The single coding agent from Project 1 is still included: `python -m agent.main`.

## Project structure

```
agent/            # Project 1: the agent loop and tools (reused by every factory role)
  loop.py         #   agent loop, now with per-role prompt, tools and stats
  tools.py        #   6 tools + sandbox + write scopes + undo
  llm.py          #   LLM client (retries on rate limits, counts tokens)
factory/          # Project 2
  roles.py        #   the 6 team roles: prompts, tools, write scopes
  pipeline.py     #   the orchestrator: stages, quality gates, test→debug loop
  safety.py       #   shell command policy
  report.py       #   FACTORY_REPORT.md
  main.py         #   command-line interface
tests/            # 33 tests, using a scripted fake team (no API key needed)
examples/         # sample projects built by the factory
docs/             # architecture and design notes
```

## Tests

```bash
python -m pytest -q
```

The factory tests use a fake LLM that plays all six roles from a script. One test makes the
developer write a bug on purpose and checks that the tester's test fails, the debugger fixes it,
and the second test run passes.

## Limitations

- Builds small, standard-library Python programs (command-line tools and libraries), not web apps.
- Stages run one after another; agents do not work in parallel.
- Output quality depends on the model. Groq's free tier allows 8,000 tokens per minute, so
  each agent keeps its conversation under a token budget (`CONTEXT_TOKENS`, default 4,500) by
  shortening old tool outputs, and the client waits and retries on rate limits. Runs are
  therefore slower on the free tier.
