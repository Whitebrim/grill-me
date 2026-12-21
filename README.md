# Grill-me for Codex

Turn a rough idea into a plan, one question at a time. Grill-me checks your codebase before asking you for information, recommends an answer to each question, and adapts the next question to your decisions. It uses your language throughout the interview.

## Install on Windows

You need Git, Python 3.9 or later on your PATH as `python`, and a local Codex installation with `codex plugin` and `codex app-server`. No Python packages are required.

Open PowerShell in a folder where you can keep the checkout. Codex uses it as the local plugin source.

```powershell
git clone https://github.com/Whitebrim/grill-me.git
cd grill-me
.\install.ps1
```

Restart Codex Desktop. In **Settings → Hooks**, review and approve the five hooks from `grill-me@grill-local`. Run `python check.py` to confirm that all five report `trusted`. Codex skips hooks that are still awaiting review.

## Start an interview

1. Switch to **Plan mode** with `/plan`. If Plan is already active, skip this step.
2. Type **`/gri`**, select **`/prompts:grill-me`**, and describe your task.
3. Answer each card when ready. Codex waits for your response before asking the next question.

```text
/prompts:grill-me How should we sync game saves between two PCs that can both go offline?
```

Plan mode uses blocking cards. In Default mode, Codex Desktop can close a nonblocking card after inactivity and return an empty answer. Grill-me now directs you to Plan mode instead. Full access is a permissions setting and does not determine whether cards block.

The desktop shortcut expands to `$grill-me:interview` followed by your task. You can also use that form in the Codex CLI in Plan mode.

Grill-me works through the decisions that affect your plan. There is no fixed question limit. Ask for a summary at any point, or type `stop` to end the interview. Ask separately when you want Codex to implement the plan.

## Chat history and compaction

Each submitted interview card saves its question and answer immediately, even before the interview ends. The plugin skips empty answers, cancellations and fields marked secret. It does not record ordinary chat messages. Avoid entering sensitive information in interview cards.

After automatic or manual compaction, Codex receives the answers from that chat only. The plugin keeps separate files for different chats in the same project and skips subagent sessions. It never writes interview history to the project or shared memory. If you want to keep a particular decision across chats, explicitly ask Codex to document it after the interview.

The local files are plain UTF-8 JSON Lines in `PLUGIN_DATA/interviews/<sha256-of-session-id>.jsonl`. A typical location is `~/.codex/plugins/data/grill-me-grill-local/interviews/`. Each record contains the turn ID, question and submitted answers. The newest complete records up to 24,000 bytes are restored directly. For longer interviews, the same chat also gets a reference to its full file.

The files persist until removed. Deleting a chat may leave its file behind. Delete the matching file to prevent future restores from it. This does not erase existing Codex transcripts. Isolation applies to automatic loading. Other processes with filesystem access can still read local files.

## Update

Run these commands from the checkout. If you originally cloned a Git bundle, first run `git remote set-url origin https://github.com/Whitebrim/grill-me.git`.

```powershell
git pull --ff-only
if ($LASTEXITCODE -eq 0) { .\install.ps1 }
```

Review any changed hooks in **Settings → Hooks**.

The experimental Default mode setting from 1.1.2 is no longer needed. The installer leaves your profile settings alone. To turn it off for all chats, run `codex features disable default_mode_request_user_input`.

## How the guardrails work

The [interview skill](plugins/grill-me/skills/interview/SKILL.md) guides the conversation. The [hooks](plugins/grill-me/hooks/guard.py) handle five events.

| Event | Behavior |
| --- | --- |
| `UserPromptSubmit` | On explicit invocation, reads up to the last 256 KiB of the local session log to find the current turn's mode. Stores only the turn ID and mode under a hashed session ID in `PLUGIN_DATA`. |
| `PreToolUse` | Blocks questions in detected Default mode and rejects async forms. In Plan mode, checks for a single question and a labeled first option when choices are present. Blocks `apply_patch` and the edits listed in [hooks.json](plugins/grill-me/hooks/hooks.json). |
| `PostToolUse` | Saves submitted answers from interview cards in the active turn. |
| `SessionStart` | Restores this chat's interview answers only when the source is `compact`. |
| `Stop` | Clears the active marker while keeping the answers. An interrupted turn cannot block the next one. |

If the session record is unavailable, mode detection relies on the skill instructions. Always check that Plan mode is active. Shell commands and other tools retain their usual Codex permissions. Use read-only access if you need to prevent filesystem writes.

## Test and uninstall

Run `python tests/test_guard.py` to test the hook logic offline. Run `python check.py` to check the installed shortcut, skill, and hooks.

To uninstall, run the following commands and remove `prompts/grill-me.md` from your Codex home directory (usually `~/.codex`) if you have not customized it.

```powershell
codex plugin remove grill-me@grill-local
codex plugin marketplace remove grill-local
```
