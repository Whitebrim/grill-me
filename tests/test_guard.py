"""Test the manifest's tool selection and the same handler Codex runs."""
import json
from pathlib import Path
import re
import runpy
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
HOOKS = ROOT / "plugins/grill-me/hooks"
HANDLE = runpy.run_path(str(HOOKS / "guard.py"))["handle"]
MATCH = re.compile(json.loads((HOOKS / "hooks.json").read_text())["hooks"]["PreToolUse"][0]["matcher"])


class Guard(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = Path(tmp.name)

    def send(self, kind, session="a", turn="1", **fields):
        event = dict(session_id=session, turn_id=turn, hook_event_name=kind, **fields)
        return HANDLE(event, self.data).get("hookSpecificOutput", {})

    def deny(self, tool="apply_patch", args=None, **kw):
        if not MATCH.search(tool):
            return False
        result = self.send("PreToolUse", tool_name=tool, tool_input=args or {}, **kw)
        return result.get("permissionDecision") == "deny"

    def test_desktop_shortcut(self):
        body = (ROOT / "prompts/grill-me.md").read_text(encoding="utf-8").split("---", 2)[2].strip()
        self.assertEqual(body, "$grill-me:interview")
        for start in [body, "/grill-me", "/prompts:grill-me", "$grill-me",
                      "[$grill-me:interview](C:/My Plugins/interview/SKILL.md)"]:
            self.assertTrue(self.send("UserPromptSubmit", prompt=start + "\nТема"))
            self.assertTrue(self.deny())
            self.send("Stop", last_assistant_message="План согласован.")
            self.assertFalse(self.deny())

    def test_non_interview(self):
        for prompt in ["Объясни /grill-me", "$grill-me-extra", "Новая задача"]:
            self.assertFalse(self.send("UserPromptSubmit", prompt=prompt))
            self.assertFalse(self.deny())

    def test_read_tools_and_edits(self):
        self.send("UserPromptSubmit", prompt="/grill-me")
        for tool in ["Bash", "exec_command", "mcp__unity__read_scene", "mcp__files__list"]:
            self.assertFalse(MATCH.search(tool))
        for tool in ["apply_patch", "Write", "mcp__files__write_file", "mcp__unity__delete_object"]:
            self.assertTrue(self.deny(tool))
        self.assertFalse(self.deny(session="b"))

    def test_questions(self):
        self.send("UserPromptSubmit", prompt="/grill-me")
        question = {"title": "Формат?", "options": ["JSON", "CSV"]}
        for _ in range(100):
            self.assertFalse(self.deny("request_user_input_async", {"questions": [question]}))
        for bad in [[], [question, question], [{}], [{"title": "Q", "options": ["", "B"]}]]:
            self.assertTrue(self.deny("request_user_input", {"questions": bad}))
        self.assertFalse(self.deny("request_user_input", {"questions": [{"question": "Q"}]}))

    def test_interruption_and_cancellation(self):
        self.send("UserPromptSubmit", prompt="/grill-me")
        self.assertFalse(self.deny(turn="2"))
        self.send("UserPromptSubmit", turn="2", prompt="Следующая задача")
        self.assertFalse(list(self.data.iterdir()))
        self.send("UserPromptSubmit", turn="3", prompt="/grill-me")
        self.send("Stop", turn="1")
        self.assertTrue(self.deny(turn="3"))
        self.send("UserPromptSubmit", turn="3", prompt="стоп")
        self.assertFalse(self.deny(turn="3"))


if __name__ == "__main__":
    unittest.main()
