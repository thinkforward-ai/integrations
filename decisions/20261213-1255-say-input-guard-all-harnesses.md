# Say input guard for all harnesses

**Date:** 2026-12-13

## Problem Description

Q5 asked how the Say input guard covers Claude Code, Devin CLI, macOS, and
Windows. The user directed that every change is implemented for all
supported operating systems and harnesses, delegated to the validation roles,
which rules out keeping the guard Factory-only. Live probes by the Claude
Code and Devin CLI validators supplied the evidence below. The record
filename and date use UTC. This narrows the
[input guard decision](20261213-1225-say-input-guard-ownership.md) without
editing it.

## Decision

1. One guard script serves all three harnesses, selected with
   `--harness factory|claude|devin` (default `factory`). Each harness checks
   its own ask tool (`AskUser`, `AskUserQuestion`, `ask_user_question`), its
   own skills folder for `integrations-say`, and names its tool in the
   SessionStart reminder. Paths honour `FACTORY_HOME`, `CLAUDE_CONFIG_DIR`,
   and `DEVIN_CONFIG_HOME`, as Agent Hub's installers do.
2. The installer registers the guard in each installed harness's own
   configuration: Factory `hooks.json`, Claude Code `settings.json`, and
   Devin `config.json` (`%APPDATA%\devin` on Windows unless
   `DEVIN_CONFIG_HOME` is set), with a per-harness copy under that
   configuration's `hooks/`. Diff, approval, `--replace`, backup, verification,
   and rollback apply to every file.
3. Devin also runs Claude Code hooks and sets `CLAUDE_PROJECT_DIR`, so the
   Claude Code registration exits silently when `DEVIN_PROJECT_DIR` is set;
   Devin's own registration enforces the rule there.

## Explanation

Devin evidence (CLI 3000.13.4): `ask_user_question` sends
`tool_input.questions[].options[].label`; exit 2 blocks the call and the
agent sees stderr; Devin runs hooks from `.claude/settings.json` as well and
sets both `DEVIN_PROJECT_DIR` and `CLAUDE_PROJECT_DIR`. Claude Code evidence
(2.1.346): project hooks run, exit 2 blocks a tool call and the agent sees
stderr, and `DEVIN_PROJECT_DIR` is not set. Per-harness registration keeps
each harness guarded regardless of Devin's `read_config_from.claude` setting.

## Consequences

1. Live acceptance per harness is recorded by its validator before the task
   closes; Factory Droid's live check follows installation approval.
2. Windows and macOS have no role holder: native validation stays open as
   their owners' TODOs, and support there is not claimed.
