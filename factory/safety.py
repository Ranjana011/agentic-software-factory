"""Shell safety policy for the factory.

In Project 1 the user approved every command by hand. A factory runs many
agents for many steps, so asking every time is impractical. Instead:
  - simple "run Python / run pytest" commands are approved automatically,
  - anything else is asked (mode "ask") or refused (mode "auto"),
  - "--yes" approves everything (only for trusted demos).
"""
from typing import Callable

SAFE_PREFIXES = ("python ", "python3 ", "py ", "pytest")
# Characters that chain or redirect commands; a "safe" prefix followed by one of
# these could still run something dangerous, e.g. "python x.py && del *".
DANGEROUS = (";", "&", "|", ">", "<", "`", "$(", "\n")


def is_safe(command: str) -> bool:
    cmd = command.strip()
    return cmd.startswith(SAFE_PREFIXES) and not any(d in cmd for d in DANGEROUS)


def make_confirm(mode: str, ask: Callable[[str], str] = input) -> Callable[[str], bool]:
    """mode: 'auto' = safe only, 'ask' = safe + ask the user, 'yes' = everything."""
    def confirm(command: str) -> bool:
        if mode == "yes" or is_safe(command):
            return True
        if mode == "ask":
            return ask(f"\n  Agent wants to run: {command}\n  Allow? [y/N] ").strip().lower() == "y"
        return False
    return confirm
