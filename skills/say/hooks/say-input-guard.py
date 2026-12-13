#!/usr/bin/env python3
"""Keep Say available at agent user-input gates without approving actions.

Usage: say-input-guard.py [--harness factory|claude|devin]  (default: factory)
"""

import json
import os
from pathlib import Path
import re
import sys


def _home(env, *default):
    value = os.environ.get(env)
    return Path(value) if value else Path.home().joinpath(*default)


HARNESSES = {
    "factory": {
        "home": lambda: _home("FACTORY_HOME", ".factory"),
        "tool": "AskUser",
        "pattern": r"(?:^|[.:/])AskUser$",
    },
    "claude": {
        "home": lambda: _home("CLAUDE_CONFIG_DIR", ".claude"),
        "tool": "AskUserQuestion",
        "pattern": r"^AskUserQuestion$",
    },
    "devin": {
        "home": lambda: _home("DEVIN_CONFIG_HOME", ".config", "devin"),
        "tool": "ask_user_question",
        "pattern": r"^ask_user_question$",
    },
}

REMINDER = (
    "Say is available. Every request for user input must use {tool}, and "
    "every question must offer an explicit Say option alongside its normal "
    "choices and the built-in typed custom answer. Check this before calling "
    "{tool}, including confirmations, corrections, and transcript reviews. "
    "Selecting Say only selects an input method, never approves an action. "
    "Load integrations-say before recording; show the full transcript and "
    "require Confirm / Correct / Reject before acting on it."
)

BLOCK_MESSAGE = (
    "Say guard blocked this question: each questions[].options must include "
    'an option with label Say, for example {{"label": "Say", "description": '
    '"Answer by voice"}}. {detail}Keep the original choices; the tool adds '
    "the typed custom answer itself, so do not add one. If the four-option "
    "limit is reached, split the gate rather than omit Say. Do not fall back "
    "to a plain-text question."
)


def is_say_label(label):
    return isinstance(label, str) and label.strip().casefold() == "say"


def missing_say_questions(questions):
    """Return indexes of questions without a Say option, or None if malformed."""
    if not isinstance(questions, list) or not questions:
        return None
    missing = []
    for index, question in enumerate(questions):
        if not isinstance(question, dict):
            return None
        options = question.get("options")
        if not isinstance(options, list) or not options:
            return None
        if not any(
            isinstance(option, dict) and is_say_label(option.get("label"))
            for option in options
        ):
            missing.append(index)
    return missing


def validate_questionnaire(questionnaire):
    """Legacy text format: numbered [question] lines with [option] lines."""
    if not isinstance(questionnaire, str):
        return False
    questions = re.split(
        r"(?m)^[ \t]*\d+\.[ \t]+\[question\][ \t]*", questionnaire
    )[1:]
    return bool(questions) and all(
        re.search(r"(?im)^[ \t]*\[option\][ \t]+Say\b", question)
        for question in questions
    )


def block(detail=""):
    print(BLOCK_MESSAGE.format(detail=detail), file=sys.stderr)
    return 2


def parse_harness(argv):
    if not argv:
        return "factory"
    if len(argv) == 2 and argv[0] == "--harness" and argv[1] in HARNESSES:
        return argv[1]
    return None


def running_inside_devin():
    return bool(os.environ.get("DEVIN_PROJECT_DIR"))


def main(argv=None):
    harness = parse_harness(sys.argv[1:] if argv is None else argv)
    if harness is None:
        print("Say guard: usage: say-input-guard.py [--harness "
              + "|".join(HARNESSES) + "]", file=sys.stderr)
        return 2
    config = HARNESSES[harness]
    # Devin also loads Claude Code hooks; its own registration handles Devin.
    if harness == "claude" and running_inside_devin():
        return 0
    skill = config["home"]() / "skills/integrations-say/SKILL.md"
    if not skill.is_file():
        return 0
    try:
        event = json.load(sys.stdin)
        if not isinstance(event, dict):
            raise ValueError("Expected an object")
    except (ValueError, TypeError):
        print("Say guard could not validate the hook input.", file=sys.stderr)
        return 2

    if event.get("hook_event_name") == "SessionStart":
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "SessionStart",
                "additionalContext": REMINDER.format(tool=config["tool"]),
            }
        }))
        return 0

    if event.get("hook_event_name") != "PreToolUse" or not re.search(
        config["pattern"], str(event.get("tool_name", ""))
    ):
        return 0
    tool_input = event.get("tool_input")
    if not isinstance(tool_input, dict):
        return block("The hook input has no tool_input object. ")

    if "questions" in tool_input:
        missing = missing_say_questions(tool_input["questions"])
        if missing is None:
            return block(
                "questions must be a non-empty list of objects, each with a "
                "non-empty options list. "
            )
        if missing:
            numbers = ", ".join(str(index + 1) for index in missing)
            return block(f"Question(s) {numbers} lack a Say option. ")
        return 0

    if validate_questionnaire(tool_input.get("questionnaire")):
        return 0
    return block("tool_input has no questions list. ")


if __name__ == "__main__":
    sys.exit(main())
