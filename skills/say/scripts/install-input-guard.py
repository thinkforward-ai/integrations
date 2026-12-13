#!/usr/bin/env python3
"""Install the Say input guard as a hook in each installed agent harness.

Without --apply, only report the planned changes as unified diffs.
With --apply, write additions; replacing an existing guard file or guard
registration that differs also needs --replace, after the diff was reviewed.
Harnesses: Factory Droid (factory), Claude Code (claude), Devin CLI (devin).
Each is handled when its configuration directory exists, or when named
with --harness.
"""

import argparse
import difflib
import filecmp
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import time


GUARD_NAME = "say-input-guard.py"
TIMEOUT = 5
SOURCE = Path(__file__).resolve().parent.parent / "hooks" / GUARD_NAME
MATCHERS = {
    "factory": "(^|[.:/])AskUser$",
    "claude": "^AskUserQuestion$",
    "devin": "^ask_user_question$",
}

EXIT_CHANGES_PENDING = 3
EXIT_REVIEW_REQUIRED = 4


class InstallError(Exception):
    pass


def windows():
    return os.name == "nt"


def env_path(name, *default):
    value = os.environ.get(name)
    return Path(value) if value else Path.home().joinpath(*default)


def harness_paths(name):
    """Return (detection dir, config file, hooks root key or None)."""
    if name == "factory":
        home = env_path("FACTORY_HOME", ".factory")
        return home, home / "hooks.json", None
    if name == "claude":
        home = env_path("CLAUDE_CONFIG_DIR", ".claude")
        return home, home / "settings.json", "hooks"
    if os.environ.get("DEVIN_CONFIG_HOME"):
        home = Path(os.environ["DEVIN_CONFIG_HOME"])
    elif windows() and os.environ.get("APPDATA"):
        home = Path(os.environ["APPDATA"]) / "devin"
    else:
        home = Path.home() / ".config" / "devin"
    return home, home / "config.json", "hooks"


def guard_command(target, harness, on_windows=None):
    on_windows = windows() if on_windows is None else on_windows
    if on_windows:
        # Windows hook commands are not run by a POSIX shell, and python3 may be
        # the Microsoft Store stub, so use the running interpreter and Windows quoting.
        return subprocess.list2cmdline(
            [sys.executable, str(target), "--harness", harness])
    python = shutil.which("python3") or sys.executable
    return " ".join(shlex.quote(part) for part in
                    (python, str(target), "--harness", harness))


def desired_groups(command, harness):
    hook = {"type": "command", "command": command, "timeout": TIMEOUT}
    return {
        "SessionStart": {"hooks": [dict(hook)]},
        "PreToolUse": {"matcher": MATCHERS[harness], "hooks": [dict(hook)]},
    }


def references_guard(hook):
    return isinstance(hook, dict) and GUARD_NAME in str(hook.get("command", ""))


def load_json(path):
    if not path.exists():
        return {}, None
    text = path.read_text(encoding="utf-8")
    try:
        config = json.loads(text)
    except ValueError as error:
        raise InstallError(f"{path} is not valid JSON: {error}") from None
    if not isinstance(config, dict):
        raise InstallError(f"{path} must contain a JSON object")
    return config, text


def hooks_of(config, key, path):
    hooks = config if key is None else config.get(key, {})
    if not isinstance(hooks, dict):
        raise InstallError(f"{path}: hooks must be an object")
    for event, groups in hooks.items():
        if not isinstance(groups, list):
            raise InstallError(f"{path}: {event} must be a list of hook groups")
    return hooks


def plan_hooks(hooks, command, harness):
    """Return (new_hooks, changed, replaces_existing)."""
    new = json.loads(json.dumps(hooks))
    changed = replaces = False
    for event, wanted in desired_groups(command, harness).items():
        groups = new.get(event, [])
        ours = [
            hook
            for group in groups if isinstance(group, dict)
            for hook in group.get("hooks", []) if references_guard(hook)
        ]
        if groups.count(wanted) == 1 and len(ours) == 1:
            continue
        kept = []
        for group in groups:
            if isinstance(group, dict) and isinstance(group.get("hooks"), list):
                remaining = [h for h in group["hooks"] if not references_guard(h)]
                if len(remaining) != len(group["hooks"]):
                    replaces = True
                    if not remaining:
                        continue
                    group = dict(group, hooks=remaining)
            kept.append(group)
        new[event] = kept + [wanted]
        changed = True
    return new, changed, replaces


def diff(old, new, path):
    return "".join(difflib.unified_diff(
        (old or "").splitlines(keepends=True),
        new.splitlines(keepends=True),
        fromfile=f"{path} (current)" if old is not None else "/dev/null",
        tofile=f"{path} (planned)",
    ))


def write_verified(path, content, mode):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        os.chmod(temp, mode)
        os.replace(temp, path)
    except BaseException:
        Path(temp).unlink(missing_ok=True)
        raise
    if path.read_text(encoding="utf-8") != content:
        raise InstallError(f"cannot verify {path} after writing")


def plan_harness(name, source_text):
    """Return a list of (path, old_text, new_text, replaces, default_mode)."""
    home, config_path, key = harness_paths(name)
    target = config_path.parent / "hooks" / GUARD_NAME
    changes = []
    current = target.read_text(encoding="utf-8") if target.exists() else None
    if current != source_text:
        changes.append((target, current, source_text, current is not None, 0o755))
    config, config_text = load_json(config_path)
    hooks, changed, replaces = plan_hooks(
        hooks_of(config, key, config_path), guard_command(target, name), name)
    if changed:
        new_config = hooks if key is None else dict(config, **{key: hooks})
        changes.append((config_path, config_text,
                        json.dumps(new_config, indent=2) + "\n", replaces, 0o644))
    return changes


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--apply", action="store_true",
                        help="write the planned changes")
    parser.add_argument("--replace", action="store_true",
                        help="with --apply, replace a differing guard or registration")
    parser.add_argument("--harness", action="append", choices=sorted(MATCHERS),
                        help="limit to this harness (repeatable)")
    parser.add_argument("--hub-home", type=Path, default=Path(
        os.environ.get("AGENT_HUB_HOME") or Path.home() / ".agent-hub"))
    args = parser.parse_args(argv)

    try:
        source_text = SOURCE.read_text(encoding="utf-8")
        names = args.harness or [
            name for name in ("factory", "claude", "devin")
            if harness_paths(name)[0].is_dir()]
        if not names:
            print("No supported agent harness configuration found; nothing to do.")
            return 0
        plans = {name: plan_harness(name, source_text) for name in names}
        changes = [change for name in names for change in plans[name]]
        for name in names:
            if not plans[name]:
                print(f"{name}: Say input guard is up to date.")
        if not changes:
            return 0
        for path, old, new, _, _ in changes:
            print(f"Planned change to {path}:")
            print(diff(old, new, path), end="")
        replaces = any(change[3] for change in changes)
        if not args.apply:
            print("No changes made. Review the diff, then rerun with --apply"
                  + (" --replace." if replaces else "."))
            return EXIT_CHANGES_PENDING
        if replaces and not args.replace:
            print("Existing guard content differs; no changes made. Review the "
                  "diff and rerun with --apply --replace to replace it.",
                  file=sys.stderr)
            return EXIT_REVIEW_REQUIRED

        backup = args.hub_home / "backups" / "say-input-guard" / time.strftime(
            "%Y%m%dT%H%M%SZ", time.gmtime())
        saved = {}
        for index, (path, old, _, _, _) in enumerate(changes):
            if old is not None:
                copy = backup / str(index) / path.name
                copy.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, copy)
                if not filecmp.cmp(path, copy, shallow=False):
                    raise InstallError(f"cannot verify backup of {path}")
                saved[path] = copy
                print(f"Backed up {path} to {copy}")

        written = []
        try:
            for path, _, new, _, default_mode in changes:
                mode = path.stat().st_mode & 0o777 if path.exists() else default_mode
                write_verified(path, new, mode)
                written.append(path)
        except BaseException:
            for path in written:
                if path in saved:
                    shutil.copy2(saved[path], path)
                else:
                    path.unlink(missing_ok=True)
            print("Installation failed; restored previous files.", file=sys.stderr)
            raise
        for path in written:
            print(f"Updated {path}")
        return 0
    except InstallError as error:
        print(f"Say input guard installation stopped: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
