"""Writes FACTORY_REPORT.md: what each agent did, how long it took, and the test history."""
from datetime import datetime
from pathlib import Path

SKIP = {"__pycache__", ".pytest_cache"}


def _tree(root: Path) -> str:
    lines = []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if any(part in SKIP for part in rel.parts) or p.is_dir():
            continue
        lines.append(rel.as_posix())
    return "\n".join(lines)


def write_report(factory, error: str | None = None) -> Path:
    s = factory.stages
    total_time = sum(x.seconds for x in s)
    final = factory.test_runs[-1] if factory.test_runs else None
    if error:
        status = f"STOPPED: {error}"
    elif final and final.ok:
        status = f"SUCCESS: all {final.passed} tests pass"
    else:
        status = "FINISHED WITH FAILING TESTS" if final else "NO TESTS RUN"

    out = [
        "# Factory run report", "",
        f"- **Idea:** {factory.idea}",
        f"- **Date:** {datetime.now():%Y-%m-%d %H:%M}",
        f"- **Result:** {status}",
        f"- **Total agent time:** {total_time:.0f} s across {len(s)} stages, "
        f"{sum(x.tool_calls for x in s)} tool calls, {sum(x.tokens for x in s):,} tokens", "",
        "## Stages", "",
        "| Stage | Agent | Time (s) | LLM steps | Tool calls | Tokens |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    out += [f"| {x.name} | {x.role} | {x.seconds} | {x.steps} | {x.tool_calls} | {x.tokens:,} |"
            for x in s]
    out += ["", "## Test runs (run by the orchestrator)", "",
            "| When | Passed | Failed | Result |", "| --- | ---: | ---: | --- |"]
    out += [f"| {t.label} | {t.passed} | {t.failed} | {'pass' if t.ok else 'FAIL'} |"
            for t in factory.test_runs]
    out += ["", "## Agent summaries", ""]
    for x in s:
        out += [f"### {x.name}: {x.role}", "", x.summary or "(no summary)", ""]
    out += ["## Files produced", "", "```", _tree(factory.root), "```", ""]

    path = factory.root / "FACTORY_REPORT.md"
    path.write_text("\n".join(out), encoding="utf-8")
    return path
