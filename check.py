"""Verify the plugin the local Codex app server actually sees. Never change trust."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import threading

PLUGIN = "grill-me@grill-local"


def call(method, params, number=None):
    msg = {"method": method, "params": params}
    if number is not None:
        msg["id"] = number
    server.stdin.write(json.dumps(msg) + "\n")
    server.stdin.flush()
    if number is None:
        return
    for line in server.stdout:
        reply = json.loads(line)
        if reply.get("id") == number:
            if "error" in reply:
                raise RuntimeError(reply["error"])
            return reply["result"]
    raise RuntimeError("Codex stopped or timed out")


def listing(kind, number):
    result = call(kind + "/list", {"cwds": [os.getcwd()], "forceReload": True}, number)
    return [x for x in result["data"][0][kind] if x.get("pluginId") == PLUGIN and x["enabled"]]


if __name__ == "__main__":
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    prompt = (home / "prompts/grill-me.md").read_text(encoding="utf-8")
    if prompt.strip().splitlines()[-1] != "$grill-me:interview":
        raise SystemExit("Incorrect /prompts:grill-me shortcut")
    server = subprocess.Popen([shutil.which("codex"), "app-server", "--stdio"],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, encoding="utf-8")
    timer = threading.Timer(20, server.kill)
    timer.start()
    try:
        call("initialize", {"clientInfo": {"name": "grill_check", "version": "1"}}, 1)
        call("initialized", {})
        skills, hooks = listing("skills", 2), listing("hooks", 3)
        if [s["name"] for s in skills] != ["grill-me:interview"]:
            raise SystemExit("Codex did not load grill-me:interview")
        expected = ["postToolUse", "preToolUse", "sessionStart", "stop", "userPromptSubmit"]
        if sorted(h["eventName"] for h in hooks) != expected:
            raise SystemExit("Codex did not register all five hooks")
        for hook in hooks:
            print(hook["eventName"], hook["trustStatus"])
        if any(h["trustStatus"] != "trusted" for h in hooks):
            print("Review grill-me@grill-local in Settings > Hooks. Pending hooks do not run.")
    finally:
        server.stdin.close()
        server.wait()
        timer.cancel()
