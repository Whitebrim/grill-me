"""Turn-scoped Codex hooks. No prompts, answers or transcript are stored."""
import hashlib
import json
import os
from pathlib import Path
import re
import sys

START = re.compile(r"^(?:[/@$]grill-me(?::interview)?|/prompts:grill-me)(?=\s|$)", re.I)
QUESTIONS = {"request_user_input", "mcp__message_user__request_user_input"}
SWITCH = ("Do not open a question in Default mode. Tell the user in their language "
          "to switch to /plan and then select /prompts:grill-me via /gri. End the turn.")
WAIT = ("Only in Plan mode, use request_user_input alone with one question and a recommendation. "
        "Never use async questions. Wait silently for a submitted answer. "
        "An empty response is not a choice or a cancellation.")


def interview_mode(event):
    # Full access reports bypassPermissions in BOTH Plan and Default. The start
    # record carries the actual mode. Inspect only the tail at explicit invocation.
    path = event.get("transcript_path")
    turn = event.get("turn_id")
    if path and turn:
        try:
            with open(path, "rb") as stream:
                stream.seek(max(0, stream.seek(0, 2) - 262144))
                for line in reversed(stream.read().splitlines()):
                    if b'"task_started"' not in line or turn.encode() not in line:
                        continue
                    rec = json.loads(line).get("payload", {})
                    if rec.get("type") == "task_started" and rec.get("turn_id") == turn:
                        return rec.get("collaboration_mode_kind") or "unknown"
        except (OSError, ValueError):
            pass
    return "plan" if event.get("permission_mode") == "plan" else "unknown"


def valid_question(args):
    items = args.get("questions")
    if not isinstance(items, list) or len(items) != 1 or not isinstance(items[0], dict):
        return False
    item = items[0]
    title = item.get("question") or item.get("title")
    if not isinstance(title, str) or not title.strip():
        return False
    choices = item.get("options")
    if choices is None:  # Free text: the recommendation belongs in the question.
        return True
    if not isinstance(choices, list) or not choices:
        return False
    first = choices[0]
    label = first.get("label") if isinstance(first, dict) else first
    return isinstance(label, str) and bool(label.strip())


def handle(event, data):
    kind = event["hook_event_name"]
    session = hashlib.sha256(event["session_id"].encode()).hexdigest()
    marker = data / (session + ".turn")
    turn = event.get("turn_id") or ""
    if kind == "UserPromptSubmit":
        # Desktop may serialize a selected skill as a Markdown link.
        text = re.sub(r"^\[([^]]+)\]\([^)]+\)(?=\s|$)", r"\1", event["prompt"].strip())
        if text.casefold() in {"стоп", "отмена", "stop", "cancel"}:
            marker.unlink(missing_ok=True)
            return {}
        if START.match(text):
            data.mkdir(parents=True, exist_ok=True)
            mode = interview_mode(event)
            marker.write_text(turn + "\n" + mode, encoding="utf-8")
            instruction = SWITCH if mode == "default" else WAIT
            return {"hookSpecificOutput": {"hookEventName": kind, "additionalContext":
                    "Use $grill-me:interview. Read only. " + instruction}}
    try:
        active, _, mode = marker.read_text(encoding="utf-8").partition("\n")
    except FileNotFoundError:
        return {}
    if active != turn:
        if kind == "UserPromptSubmit":  # An interrupted turn may have missed Stop.
            marker.unlink(missing_ok=True)
        return {}
    if kind == "Stop":
        marker.unlink(missing_ok=True)
    elif kind == "PreToolUse":
        # hooks.json selects explicit edits and question tools only.
        name = event["tool_name"]
        if mode == "default":
            reason = SWITCH
        elif name in QUESTIONS:
            if valid_question(event.get("tool_input") or {}):
                return {}
            reason = "Ask one question. Include a recommendation and put it first if offering options."
        elif name.endswith("request_user_input_async") or name == "ask_question":
            reason = WAIT
        else:
            reason = "Grill-me is interviewing. Defer changes until after the interview."
        return {"hookSpecificOutput": {"hookEventName": kind, "permissionDecision": "deny",
                                        "permissionDecisionReason": reason}}
    return {}


if __name__ == "__main__":
    print(json.dumps(handle(json.load(sys.stdin.buffer), Path(os.environ["PLUGIN_DATA"]))))
