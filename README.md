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

Restart Codex Desktop. In **Settings → Hooks**, review and approve the three hooks from `grill-me@grill-local`. Run `python check.py` to confirm that all three report `trusted`. Codex skips hooks that are still awaiting review.

## Choose how to answer

For **blocking question cards**, switch to Plan mode with `/plan` before starting the interview. Codex waits at each card for your reply. Grill-me asks the model to finish its research before opening a card and to leave the card as the only pending action.

To use the same question tool in Default mode, run `.\install.ps1 -EnableDefaultModeQuestions` and restart Codex. This optional switch enables the experimental `default_mode_request_user_input` feature for your entire Codex profile. Client support varies. Default mode can mark the card as nonblocking. Use Plan mode if you need a guaranteed blocking card. To undo the setting, run `codex features disable default_mode_request_user_input`.

If the waiting tool is unavailable, Grill-me asks one question in chat and ends the turn. Reply when ready. It does not use a timer or treat silence as an answer.

## Start an interview

In Codex Desktop, type **`/gri`**, select **`/prompts:grill-me`**, and describe your task.

```text
/prompts:grill-me How should we sync game saves between two PCs that can both go offline?
```

The desktop shortcut expands to `$grill-me:interview` followed by your task. You can also use that form directly in the Codex CLI.

Grill-me works through the decisions that affect your plan. There is no fixed question limit. Ask for a summary at any point, or type `stop` to end the interview. Ask separately when you want Codex to implement the plan.

## Update

Run these commands from the checkout. If you originally cloned a Git bundle, first run `git remote set-url origin https://github.com/Whitebrim/grill-me.git`.

```powershell
git pull --ff-only
if ($LASTEXITCODE -eq 0) { .\install.ps1 }
```

Review any changed hooks in **Settings → Hooks**.

## How the guardrails work

The [interview skill](plugins/grill-me/skills/interview/SKILL.md) guides the conversation. The [hooks](plugins/grill-me/hooks/guard.py) handle three events.

| Event | Behavior |
| --- | --- |
| `UserPromptSubmit` | Marks the interview turn. The plugin stores only a turn ID in `PLUGIN_DATA`, using a hash of the session ID as the filename. |
| `PreToolUse` | Rejects asynchronous question calls that reach the hook. Checks for one question and a labeled first option when choices are present. Blocks `apply_patch` and the edit operations listed in [hooks.json](plugins/grill-me/hooks/hooks.json). |
| `Stop` | Clears the marker regardless of the final wording. An interrupted turn cannot block the next one. |

Shell commands and other tools retain their usual Codex permissions. Use read-only access if you need to prevent filesystem writes. If Codex falls back to plain chat, hook protection applies only to the turn that started the interview. Prefix your next reply with the command to activate it again.

## Test and uninstall

Run `python tests/test_guard.py` to test the hook logic offline. Run `python check.py` to check the installed shortcut, skill, and hooks.

To uninstall, run the following commands and remove `prompts/grill-me.md` from your Codex home directory (usually `~/.codex`) if you have not customized it.

```powershell
codex plugin remove grill-me@grill-local
codex plugin marketplace remove grill-local
```
