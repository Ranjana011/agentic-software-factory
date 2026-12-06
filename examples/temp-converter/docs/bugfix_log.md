# Bug fix log

## Human review after the automatic debug rounds

The factory's tester and debugger left 6 of 31 tests failing. The debugger's attempts in later
rounds made things worse and were undone automatically. A human review found:

| Failing test | Root cause | Fix |
| --- | --- | --- |
| `test_ac4_parse_celsius_flag`, `test_ac4_parse_fahrenheit_flag`, `test_ac4_negative_value`, `test_ac4_float_value` | The tests used names that are not in the design (`ns.celsius`, `ns.fahrenheit`, a numeric `ns.value`). docs/design.md says `parse_args` returns `value` as text and `unit` as "c" or "f". | Tests corrected to match the design. |
| `test_ac4_invalid_value_rejected` | The test expected argparse to reject "hot", but the design says `main()` checks the value and returns exit code 1. | Test now checks `main(["hot", "-c"]) == 1`. |
| `test_main_missing_args_returns_error` | Real code bug: argparse raises `SystemExit` on missing arguments, which `main()` did not catch, so the program crashed instead of returning exit code 1. | `main()` now catches `SystemExit` and returns 1. |

Result: 31 of 31 tests pass.
