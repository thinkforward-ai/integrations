# Install and validate the Say input guard in every harness

**Decision:** [Say input guard for all harnesses](../decisions/20261213-1255-say-input-guard-all-harnesses.md), narrowing the [input guard decision](../decisions/20261213-1225-say-input-guard-ownership.md).

## What

1. Source: `skills/say/hooks/say-input-guard.py`, `skills/say/scripts/install-input-guard.py`, and `tests/say/test_say_input_guard.py` (done).
2. Installation on this machine (done, on the user's request): the installed say skill and `tools/say` resources were updated from the source, then the installer ran with `--apply --replace` for all three harnesses; backups are under `~/.agent-hub/backups/`.
3. Open: native Windows and macOS validation by their owners; the task stays open until then.

## Acceptance

1. All tests in `tests/say/test_say_input_guard.py` pass.
2. Each harness role confirms live that an ask-user call with Say is accepted, one without Say is blocked, and the SessionStart reminder reaches the agent.
3. Windows and macOS stay open as owner TODOs until a role holder validates them natively.

## Evidence per role

1. **Linux validator:** 20 tests pass on Ubuntu (guard per harness, Devin de-duplication, legacy format, malformed input, installer diff/approval/backup/rollback, Windows and POSIX quoting).
2. **Claude Code validator (2.1.346, interactive):** `AskUserQuestion` sends `questions[].options[].label`; a question without Say was blocked with the guard message; one with Say showed the question UI; the agent quoted the reminder naming `AskUserQuestion`. Project-level hooks in a temp folder; user config unchanged.
3. **Devin CLI validator (3000.17.16, print mode):** with both Devin and Claude Code registrations, a question without Say was blocked once by the Devin registration; one with Say was allowed; the Claude Code registration stayed silent; the reminder named `ask_user_question`. Devin runs hooks before its schema check and requires option descriptions.
4. **Factory Droid validator (live, after installation on 2026-12-13):** an `AskUser` call without Say was blocked with the new guard message; one with Say reached the user and was answered. Installed copies in all three harnesses pass sample events (exit 0 with Say, exit 2 without) and keep unrelated hooks.
5. **Windows owner:** not assigned; TODO. The installer uses Windows quoting and `%APPDATA%\devin` for Devin; unverified. See Agent Hub Q11 for Devin's Windows paths.
6. **macOS owner:** not assigned; TODO. POSIX paths and quoting as on Linux; unverified.
