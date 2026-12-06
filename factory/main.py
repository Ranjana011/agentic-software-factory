"""Run the Agentic Software Factory from the command line.

Examples:
    python -m factory.main "A command-line to-do list that saves tasks to a JSON file"
    python -m factory.main "A unit converter for km, miles, kg and pounds" --name converter
    python -m factory.main "..." --review      # approve requirements and design yourself
    python -m factory.main "..." --shell auto  # never ask; only safe python/pytest commands run
"""
import argparse
import re
import sys
from pathlib import Path

from agent.config import load_config
from agent.llm import LLMClient

from .pipeline import Factory, StageFailed
from .report import write_report
from .safety import make_confirm

BOLD, CYAN, YELLOW, GREEN, RED, DIM, RESET = (
    "\033[1m", "\033[36m", "\033[33m", "\033[32m", "\033[31m", "\033[2m", "\033[0m")


def show(kind: str, data: dict) -> None:
    if kind == "stage_start":
        print(f"\n{BOLD}{CYAN}=== {data['name']} · {data['role']} ==={RESET}")
    elif kind == "tool_call":
        args = ", ".join(f"{k}={str(v)[:50]!r}" for k, v in data["args"].items())
        print(f"{YELLOW}  🔧 {data['name']}({args}){RESET}")
    elif kind == "tool_result" and data["result"].startswith("Error"):
        print(f"{DIM}     ↳ {data['result'][:120]}{RESET}")
    elif kind == "rolled_back":
        print(f"{RED}  ↩ Round {data['round']} made it worse ({data['after'].passed} passed, "
              f"{data['after'].failed} failed); undoing it and keeping the earlier code{RESET}")
    elif kind == "stage_skipped":
        print(f"{DIM}=== {data['result'].name} · skipped (already done) ==={RESET}")
    elif kind == "reminder":
        print(f"{YELLOW}  ⏰ {data['expect']} was not saved; reminding the agent{RESET}")
    elif kind == "stage_end":
        r = data["result"]
        print(f"{GREEN}  ✔ done in {r.seconds}s · {r.tool_calls} tool calls{RESET}")
        for line in r.summary.splitlines()[:6]:
            print(f"{DIM}    {line}{RESET}")
    elif kind == "tests":
        t = data["run"]
        colour = GREEN if t.ok else RED
        print(f"{colour}{BOLD}  🧪 Tests {t.label}: {t.passed} passed, {t.failed} failed{RESET}")


def review(stage: str, path: Path) -> str:
    print(f"\n{BOLD}👀 Review {stage}:{RESET} open {path}")
    return input("  Press Enter to approve, or type feedback for the agent: ")


def slug(text: str) -> str:
    words = re.findall(r"[a-z0-9]+", text.lower())[:4]
    return "-".join(words) or "project"


def main() -> None:
    ap = argparse.ArgumentParser(description="Agentic Software Factory")
    ap.add_argument("idea", help="What to build, in plain English")
    ap.add_argument("--name", help="Project folder name (default: from the idea)")
    ap.add_argument("--out", default="output", help="Parent folder for projects (default: output)")
    ap.add_argument("--shell", choices=["ask", "auto", "yes"], default="ask",
                    help="ask: safe commands run, others ask you (default) · "
                         "auto: only safe commands · yes: allow everything")
    ap.add_argument("--review", action="store_true", help="Approve requirements and design yourself")
    ap.add_argument("--resume", action="store_true",
                    help="Continue a stopped run in the same folder, skipping finished stages")
    ap.add_argument("--fix-rounds", type=int, default=3, help="Max debug rounds (default 3)")
    args = ap.parse_args()

    cfg = load_config()
    project = Path(args.out) / (args.name or slug(args.idea))
    if project.exists() and any(project.iterdir()) and not args.resume:
        sys.exit(f"{project} already exists. Add --resume to continue it, or choose another --name.")

    factory = Factory(
        llm=LLMClient(cfg.api_key, cfg.model, cfg.base_url, cfg.max_output_tokens),
        project_dir=project,
        confirm=make_confirm(args.shell),
        max_fix_rounds=args.fix_rounds,
        on_event=show,
        review=review if args.review else None,
        context_tokens=cfg.context_tokens,
        resume=args.resume,
    )
    print(f"{BOLD}🏭 Agentic Software Factory{RESET} · {cfg.provider}/{cfg.model}")
    print(f"Idea: {args.idea}\nProject folder: {project}")

    try:
        ok = factory.run(args.idea)
    except StageFailed as e:
        write_report(factory, error=str(e))
        print(f"\n{RED}Stopped: {e}{RESET}\nSee {project / 'FACTORY_REPORT.md'}")
        sys.exit(1)
    except KeyboardInterrupt:
        write_report(factory, error="stopped by the user")
        sys.exit("\nStopped by the user.")

    colour = GREEN if ok else RED
    print(f"\n{colour}{BOLD}{'✅ Finished: all tests pass' if ok else '⚠ Finished, but some tests still fail'}{RESET}")
    print(f"Project: {project}\nReport:  {project / 'FACTORY_REPORT.md'}")


if __name__ == "__main__":
    main()
