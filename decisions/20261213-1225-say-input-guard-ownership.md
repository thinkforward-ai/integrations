# Say input guard owned by the say integration

**Date:** 2026-12-13

## Problem Description

`~/.factory/hooks/say-input-guard.py` runs before every Factory Droid
`AskUser` call and blocks questions without a Say option. It was installed
by hand and is tracked in no repository. It read only the legacy
`tool_input.questionnaire` text, while the current `AskUser` tool sends
structured `tool_input.questions`. The guard therefore blocked every call,
including ones with a Say option, and agents could not ask the user
anything. The user reported the problem with required behavior and
acceptance checks, and delegated the choice of owning repository between
Agent Hub and Integrations. The record filename and date use UTC.

## Decision

1. Integrations owns the guard as a resource of the `say` integration:
   `skills/say/hooks/say-input-guard.py`, declared in the say skill metadata.
2. The guard accepts structured `questions` when every question has an option
   whose trimmed label equals `Say`, ignoring case, and keeps the legacy
   `questionnaire` check as a fallback. Missing or malformed input, a question
   without Say, and invalid hook JSON block with exit 2. The block message
   names the structured format. The SessionStart reminder, the rule that
   choosing Say never approves an action, and the no-op when
   `integrations-say` is not installed are unchanged.
3. Deployment is a say extra setup step, the same pattern as its model
   downloads, using the bundled `scripts/install-input-guard.py`. It copies
   the guard to `~/.factory/hooks/` and registers it in `~/.factory/hooks.json`
   for `SessionStart` and `PreToolUse` (matcher `(^|[.:/])AskUser$`). It shows
   unified diffs first, writes only with `--apply`, and replaces a differing
   guard or registration only with `--replace` after review. It backs up
   replaced files under Hub home, verifies writes, restores on failure, and
   preserves unrelated hooks.
4. Python standard library only; tests live in
   `tests/say/test_say_input_guard.py`.

## Explanation

The guard's logic is specific to Say: it enforces the Say option, checks for
the installed `integrations-say` skill, and states Say's transcript-review
rule. Integrations owns tool-specific skills and all their resources, while
Agent Hub owns shared runtime and the generic installation skill. The say
design already places integration-specific setup in the skill body without
changing the shared installation skill or metadata schema, so this needs no
Agent Hub change. The hook files live in the Droid client's own configuration
directory, which is where Droid reads hooks; this is client hook
registration, not a shell startup-file edit or new `.local`/`.config` storage.

## Consequences

1. Add the guard, its installer, the metadata entries, the setup step, and
   tests to this repository.
2. Deploying to a machine follows the shared installation approval: show the
   installer's diff, ask `Allow` / `Reject`, and use `--replace` only when a
   differing local guard was explicitly approved for replacement.
3. Other clients (Devin CLI, Claude Code) and other platforms have no guard;
   Windows and macOS remain unverified.
