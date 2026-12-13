import json
import os
from pathlib import Path
import runpy
import shlex
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
GUARD = ROOT / "skills/say/hooks/say-input-guard.py"
INSTALLER = ROOT / "skills/say/scripts/install-input-guard.py"
HARNESS_ENV = ("FACTORY_HOME", "CLAUDE_CONFIG_DIR", "DEVIN_CONFIG_HOME",
               "DEVIN_PROJECT_DIR", "AGENT_HUB_HOME", "APPDATA")
TOOLS = {"factory": "AskUser", "claude": "AskUserQuestion",
         "devin": "ask_user_question"}
HOMES = {"factory": ".factory", "claude": ".claude", "devin": ".config/devin"}


def clean_env(home, **extra):
    env = {k: v for k, v in os.environ.items() if k not in HARNESS_ENV}
    env["HOME"] = str(home)
    env.update(extra)
    return env


def question(*labels):
    return {
        "question": "Which one?",
        "header": "Pick",
        "context": "Context.",
        "multiSelect": False,
        "options": [{"label": label, "description": "d"} for label in labels],
    }


def ask(*questions, tool="AskUser", **extra):
    tool_input = {"questions": list(questions)} if questions else {}
    tool_input.update(extra)
    return {"hook_event_name": "PreToolUse", "tool_name": tool,
            "tool_input": tool_input}


class GuardTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        for name in HOMES.values():
            skill = self.home / name / "skills/integrations-say/SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text("---\nname: integrations-say\n---\n")

    def run_guard(self, event, raw=None, harness=None, **env):
        args = [sys.executable, str(GUARD)]
        if harness:
            args += ["--harness", harness]
        stdin = raw if raw is not None else json.dumps(event)
        return subprocess.run(args, input=stdin, text=True, capture_output=True,
                              env=clean_env(self.home, **env), check=False)

    def assertAllowed(self, event, **kwargs):
        result = self.run_guard(event, **kwargs)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def assertBlocked(self, event=None, raw=None, **kwargs):
        result = self.run_guard(event, raw, **kwargs)
        self.assertEqual(result.returncode, 2, result.stdout)
        return result

    def test_every_question_with_say_is_allowed(self):
        self.assertAllowed(ask(question("Yes", "Say"), question("Say", "No")))

    def test_one_question_without_say_is_blocked(self):
        result = self.assertBlocked(ask(question("Yes", "Say"), question("A", "B")))
        self.assertIn("each questions[].options must include an option with label Say",
                      result.stderr)
        self.assertIn("Question(s) 2 lack a Say option", result.stderr)
        self.assertNotIn("[option] Say", result.stderr)

    def test_say_position_and_four_options(self):
        for labels in (("Say", "A", "B"), ("A", "Say", "B"), ("A", "B", "Say"),
                       ("A", "B", "C", "Say"), ("Say", "A")):
            with self.subTest(labels=labels):
                self.assertAllowed(ask(question(*labels)))

    def test_label_must_be_say_word(self):
        for label in ("Say", "say", "SAY", "  Say  "):
            with self.subTest(label=label):
                self.assertAllowed(ask(question("A", label)))
        for label in ("Sayings", "Essay", "[option] Say", ""):
            with self.subTest(label=label):
                self.assertBlocked(ask(question("A", label)))

    def test_legacy_questionnaire_is_allowed(self):
        text = ("1. [question] First?\n[option] Yes\n[option] Say\n"
                "2. [question] Second?\n[option] Say\n[option] No\n")
        self.assertAllowed(ask(questionnaire=text))
        self.assertBlocked(ask(questionnaire="1. [question] First?\n[option] Yes\n"))

    def test_missing_empty_or_malformed_input_is_blocked(self):
        self.assertIn("tool_input has no questions list", self.assertBlocked(ask()).stderr)
        flat = {"question": "q", "options": [{"label": "Say", "description": "d"}]}
        self.assertBlocked(ask(**flat))
        self.assertBlocked(ask(questions=[]))
        self.assertBlocked(ask(questions="Say"))
        self.assertBlocked(ask(questions=[{"question": "q"}]))
        self.assertBlocked(ask(questions=[{"question": "q", "options": []}]))
        self.assertBlocked(ask(questions=["Say"]))
        self.assertBlocked({"hook_event_name": "PreToolUse", "tool_name": "AskUser"})
        self.assertBlocked(raw="{not json")
        self.assertBlocked(raw="[]")

    def test_other_tools_and_missing_skill_are_ignored(self):
        result = self.assertAllowed({"hook_event_name": "PreToolUse",
                                     "tool_name": "Execute", "tool_input": {}})
        self.assertEqual((result.stdout, result.stderr), ("", ""))
        (self.home / ".factory/skills/integrations-say/SKILL.md").unlink()
        for event, raw in ((ask(question("A", "B")), None), (None, "{not json")):
            result = self.run_guard(event, raw)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))

    def test_namespaced_askuser_is_checked(self):
        self.assertBlocked(ask(question("A", "B"), tool="tools.AskUser"))

    def test_session_start_prints_reminder(self):
        result = self.assertAllowed({"hook_event_name": "SessionStart"})
        output = json.loads(result.stdout)["hookSpecificOutput"]
        self.assertEqual(output["hookEventName"], "SessionStart")
        self.assertIn("never approves an action", output["additionalContext"])
        self.assertIn("must use AskUser,", output["additionalContext"])

    def test_each_harness_checks_its_own_tool_and_skill(self):
        for harness, tool in TOOLS.items():
            with self.subTest(harness=harness):
                self.assertAllowed(ask(question("Say", "A"), tool=tool), harness=harness)
                self.assertBlocked(ask(question("A", "B"), tool=tool), harness=harness)
                other = next(t for h, t in TOOLS.items() if h != harness)
                self.assertAllowed(ask(question("A", "B"), tool=other), harness=harness)
                reminder = json.loads(self.assertAllowed(
                    {"hook_event_name": "SessionStart"}, harness=harness).stdout)
                self.assertIn(f"must use {tool},",
                              reminder["hookSpecificOutput"]["additionalContext"])
        (self.home / ".claude/skills/integrations-say/SKILL.md").unlink()
        result = self.run_guard(ask(question("A", "B"), tool="AskUserQuestion"),
                                harness="claude")
        self.assertEqual((result.returncode, result.stderr), (0, ""))

    def test_claude_registration_is_silent_inside_devin(self):
        event = ask(question("A", "B"), tool="ask_user_question")
        result = self.run_guard(event, harness="claude", DEVIN_PROJECT_DIR="/p")
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))
        session = self.run_guard({"hook_event_name": "SessionStart"},
                                 harness="claude", DEVIN_PROJECT_DIR="/p")
        self.assertEqual(session.stdout, "")
        self.assertBlocked(event, harness="devin", DEVIN_PROJECT_DIR="/p")

    def test_unknown_harness_is_blocked(self):
        self.assertBlocked(ask(question("Say", "A")), harness="cursor")


class InstallerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name) / "home dir"
        self.hub = Path(temp.name) / "hub"

    def path(self, harness, name):
        return self.home / HOMES[harness] / name

    def install(self, *args):
        return subprocess.run(
            [sys.executable, str(INSTALLER), "--hub-home", str(self.hub), *args],
            text=True, capture_output=True, env=clean_env(self.home), check=False)

    def hooks(self, harness):
        config = json.loads(self.path(harness, {
            "factory": "hooks.json", "claude": "settings.json",
            "devin": "config.json"}[harness]).read_text())
        return config if harness == "factory" else config["hooks"]

    def commands(self, harness, event):
        return [h["command"] for g in self.hooks(harness)[event] for h in g["hooks"]]

    def make_homes(self, *harnesses):
        for harness in harnesses:
            (self.home / HOMES[harness]).mkdir(parents=True)

    def test_no_harness_installed_is_noop(self):
        result = self.install("--apply")
        self.assertEqual(result.returncode, 0)
        self.assertIn("nothing to do", result.stdout)

    def test_fresh_install_all_harnesses_then_repeat_is_noop(self):
        self.make_homes("factory", "claude", "devin")
        self.assertEqual(self.install().returncode, 3)
        self.assertFalse(self.path("factory", "hooks.json").exists())
        result = self.install("--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        for harness in HOMES:
            with self.subTest(harness=harness):
                guard = self.path(harness, "hooks/say-input-guard.py")
                self.assertEqual(guard.read_text(), GUARD.read_text())
                pre = self.commands(harness, "PreToolUse")
                self.assertEqual(pre, self.commands(harness, "SessionStart"))
                self.assertEqual(shlex.split(pre[0])[-3:],
                                 [str(guard), "--harness", harness])
        matchers = {h: self.hooks(h)["PreToolUse"][0]["matcher"] for h in HOMES}
        self.assertEqual(matchers, {"factory": "(^|[.:/])AskUser$",
                                    "claude": "^AskUserQuestion$",
                                    "devin": "^ask_user_question$"})
        again = self.install("--apply")
        self.assertEqual(again.returncode, 0)
        self.assertEqual(again.stdout.count("up to date"), 3)

    def test_only_installed_harnesses_are_touched(self):
        self.make_homes("claude")
        self.assertEqual(self.install("--apply").returncode, 0)
        self.assertFalse((self.home / ".factory").exists())
        self.assertFalse((self.home / ".config").exists())

    def test_preserves_unrelated_settings_and_hooks(self):
        self.make_homes("factory", "claude")
        other = {"type": "command", "command": "bash herdr.sh session", "timeout": 10}
        self.path("factory", "hooks.json").write_text(json.dumps({
            "PostToolUse": [{"matcher": "Edit", "hooks": [other]}]}))
        self.path("claude", "settings.json").write_text(json.dumps({
            "model": "opus", "hooks": {"SessionStart": [{"hooks": [other]}]}}))
        self.assertEqual(self.install("--apply").returncode, 0)
        self.assertEqual(self.hooks("factory")["PostToolUse"],
                         [{"matcher": "Edit", "hooks": [other]}])
        settings = json.loads(self.path("claude", "settings.json").read_text())
        self.assertEqual(settings["model"], "opus")
        self.assertEqual(settings["hooks"]["SessionStart"][0], {"hooks": [other]})
        self.assertEqual(len(settings["hooks"]["SessionStart"]), 2)

    def test_differing_guard_needs_replace_and_is_backed_up(self):
        self.make_homes("factory")
        target = self.path("factory", "hooks/say-input-guard.py")
        target.parent.mkdir()
        target.write_text("# local guard\n")
        check = self.install()
        self.assertEqual(check.returncode, 3)
        self.assertIn("-# local guard", check.stdout)
        self.assertEqual(self.install("--apply").returncode, 4)
        self.assertEqual(target.read_text(), "# local guard\n")
        self.assertFalse(self.path("factory", "hooks.json").exists())
        self.assertEqual(self.install("--apply", "--replace").returncode, 0)
        self.assertEqual(target.read_text(), GUARD.read_text())
        backups = list((self.hub / "backups/say-input-guard").glob("*/*/say-input-guard.py"))
        self.assertEqual([b.read_text() for b in backups], ["# local guard\n"])

    def test_differing_registration_needs_replace(self):
        self.make_homes("devin")
        self.assertEqual(self.install("--apply").returncode, 0)
        path = self.path("devin", "config.json")
        config = json.loads(path.read_text())
        config["hooks"]["PreToolUse"][0]["hooks"][0]["timeout"] = 30
        path.write_text(json.dumps(config))
        self.assertEqual(self.install("--apply").returncode, 4)
        self.assertEqual(self.install("--apply", "--replace").returncode, 0)
        self.assertEqual([h["timeout"] for g in self.hooks("devin")["PreToolUse"]
                          for h in g["hooks"]], [5])

    def test_malformed_config_stops_without_changes(self):
        self.make_homes("factory", "claude")
        self.path("claude", "settings.json").write_text("{broken")
        result = self.install("--apply", "--replace")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.path("claude", "settings.json").read_text(), "{broken")
        self.assertFalse(self.path("factory", "hooks/say-input-guard.py").exists())

    def test_command_quoting_per_platform(self):
        command = runpy.run_path(str(INSTALLER))["guard_command"]
        target = Path("/home/a b/.factory/hooks/say-input-guard.py")
        posix = command(target, "factory", on_windows=False)
        self.assertEqual(shlex.split(posix)[-3:], [str(target), "--harness", "factory"])
        windows = command(r"C:\Users\a b\.factory\hooks\say-input-guard.py",
                          "factory", on_windows=True)
        self.assertIn(r'"C:\Users\a b\.factory\hooks\say-input-guard.py" --harness factory',
                      windows)
        self.assertNotIn("'", windows)


if __name__ == "__main__":
    unittest.main()
