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
            self.assertTrue(self.send("UserPromptSubmit", prompt=start + "\nTopic"))
            self.assertTrue(self.deny())
            self.send("Stop", last_assistant_message="Plan agreed.")
            self.assertFalse(self.deny())

    def test_non_interview(self):
        for prompt in ["Explain /grill-me", "$grill-me-extra", "New task"]:
            self.assertFalse(self.send("UserPromptSubmit", prompt=prompt))
            self.assertFalse(self.deny())

    def test_full_access_is_not_a_collaboration_mode(self):
        path = self.data / "session.jsonl"
        question = {"questions": [{"id": "q", "question": "Choose a format?"}]}
        for mode, other in [("default", "plan"), ("plan", "default")]:
            records = [{"payload": {"type": "task_started", "turn_id": turn,
                                    "collaboration_mode_kind": value}}
                       for turn, value in [("1", mode), ("unrelated", other)]]
            path.write_text("\n".join(map(json.dumps, records)), encoding="utf-8")
            result = self.send("UserPromptSubmit", prompt="$grill-me:interview Topic",
                               transcript_path=str(path), permission_mode="bypassPermissions")
            self.assertEqual(self.deny("request_user_input", question), mode == "default")
            self.assertEqual("/plan" in result["additionalContext"], mode == "default")
            self.assertFalse(self.deny("request_user_input", question, session="other"))
            self.send("Stop")

    def test_read_tools_and_edits(self):
        self.send("UserPromptSubmit", prompt="/grill-me")
        for tool in ["Bash", "exec_command", "mcp__unity__read_scene", "mcp__files__list"]:
            self.assertFalse(MATCH.search(tool))
        for tool in ["apply_patch", "Write", "mcp__files__write_file", "mcp__unity__delete_object"]:
            self.assertTrue(self.deny(tool))
        self.assertFalse(self.deny(session="b"))

    def test_async_forms_are_rejected_only_during_interviews(self):
        args = {"questions": [{"title": "Which format?", "options": ["JSON", "CSV"]}]}
        self.assertFalse(self.deny("request_user_input_async", args))
        self.send("UserPromptSubmit", prompt="$grill-me:interview Test")
        for name in ("request_user_input_async", "functions.request_user_input_async", "ask_question"):
            self.assertTrue(self.deny(name, args))
        self.assertFalse(self.deny("request_user_input_async", args, session="other"))
        self.send("Stop")
        self.assertFalse(self.deny("request_user_input_async", args))

    def test_questions(self):
        self.send("UserPromptSubmit", prompt="/grill-me")
        question = {"id": "format", "header": "Format", "question": "Which format?",
                    "options": [{"label": "JSON (Recommended)", "description": "Good for nested data."},
                                {"label": "CSV", "description": "Good for flat tables."}]}
        for _ in range(100):
            self.assertFalse(self.deny("request_user_input", {"questions": [question]}))
        self.assertFalse(self.deny("mcp__message_user__request_user_input", {"questions": [question]}))
        for bad in [[], [question, question], [{}], [{"title": "Q", "options": ["", "B"]}]]:
            self.assertTrue(self.deny("request_user_input", {"questions": bad}))
        self.assertFalse(self.deny("request_user_input", {"questions": [{"question": "Q"}]}))

    def test_interruption_and_cancellation(self):
        self.send("UserPromptSubmit", prompt="/grill-me")
        self.assertFalse(self.deny(turn="2"))
        self.send("UserPromptSubmit", turn="2", prompt="Next task")
        self.assertFalse(list(self.data.iterdir()))
        self.send("UserPromptSubmit", turn="3", prompt="/grill-me")
        self.send("Stop", turn="1")
        self.assertTrue(self.deny(turn="3"))
        self.send("UserPromptSubmit", turn="3", prompt="stop")
        self.assertFalse(self.deny(turn="3"))

    def answer(self, text="Walk via the café", secret=False, **fields):
        question = {"id": "route", "question": "How to reach the capital?", "isSecret": secret}
        response = {"answers": {"route": {"answers": [text]}}}
        self.send("PostToolUse", tool_name="request_user_input", tool_input={"questions": [question]},
                  tool_response=json.dumps(response), **fields)

    def compact(self, **fields):
        return self.send("SessionStart", source="compact", **fields).get("additionalContext", "")

    def test_restore_during_and_after_interview(self):
        self.send("UserPromptSubmit", prompt="/grill-me", permission_mode="plan")
        self.answer()
        self.assertIn("Walk via the café", self.compact())
        self.answer("On foot\nwith a guide")
        self.send("Stop")
        context = self.compact(turn="2")
        self.assertIn("How to reach the capital?", context)
        self.assertIn("On foot\\nwith a guide", context)
        self.assertEqual(context.count("Walk via the café"), 1)
        self.assertEqual(context, self.compact(turn="3"))
        self.assertFalse(self.deny(turn="2"))

    def test_isolation_in_one_workspace(self):
        self.send("UserPromptSubmit", prompt="/grill-me", permission_mode="plan")
        self.answer("first")
        self.send("UserPromptSubmit", prompt="/grill-me", session="b", permission_mode="plan")
        self.answer("second", session="b")
        self.answer("child answer", agent_id="child")
        self.assertNotIn("second", self.compact())
        self.assertNotIn("child answer", self.compact())
        self.assertNotIn('"first"', self.compact(session="b"))
        self.assertIn("second", self.compact(session="b"))
        for source in ("startup", "resume", "fork", "clear"):
            self.assertFalse(self.send("SessionStart", source=source))
        self.assertFalse(self.compact(agent_id="child"))
        self.assertFalse(self.compact(session=""))
        transcript = self.data / "other.jsonl"
        transcript.write_text(json.dumps({"type": "session_meta", "payload": {"id": "b"}}))
        self.assertFalse(self.compact(transcript_path=str(transcript)))

    def test_no_capture_outside_interview_or_without_an_answer(self):
        self.answer("unrelated")
        self.send("UserPromptSubmit", prompt="/grill-me", permission_mode="plan")
        self.answer("secret", secret=True)
        self.answer("  ")
        self.answer("unrelated", turn="2")
        for response in ['{"answers":{}}', {}, "cancel", None]:
            self.send("PostToolUse", tool_name="request_user_input", tool_response=response,
                      tool_input={"questions": [{"id": "x", "question": "ignored"}]})
        self.send("Stop")
        self.answer("late")
        self.assertFalse(self.compact())
        self.assertFalse((self.data / "interviews").exists())

    def test_long_history_is_complete_on_disk_but_bounded_in_context(self):
        self.send("UserPromptSubmit", prompt="/grill-me", permission_mode="plan")
        self.answer("oldest")
        self.answer("x" * 25000)
        self.answer("newest")
        path, = (self.data / "interviews").glob("*.jsonl")
        context = self.compact()
        self.assertIn("newest", context)
        self.assertIn(str(path), context)
        self.assertLess(len(context), 25000)
        records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(records), 3)
        self.assertEqual(records[0]["answers"], ["oldest"])


if __name__ == "__main__":
    unittest.main()
