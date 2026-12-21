---
name: interview
description: Use Grill-me when the user asks for an interview to clarify a task, plan, or design.
---

Run the interview only in Plan mode. In Default mode, briefly explain in the user's language how to switch with `/plan` and then select `/prompts:grill-me` via `/gri`. End the turn without opening a form.

In Plan mode, interview the user in their language about the task in their message or the current conversation. If the topic is unclear, start by asking what outcome they want.

- Explore each branch of the design. Resolve prerequisites before dependent decisions. Test assumptions with concrete examples and revisit affected decisions after each answer.
- Finish any investigation before asking. Look up facts in the codebase or conversation yourself. Keep the project unchanged.
- Ask exactly one question with `request_user_input` as the only call in that step. Put the recommended answer first and explain why in the option description. Never use `request_user_input_async`.
- Only a submitted answer starts the next step. While waiting, do nothing. No parallel work, progress messages, duplicate questions, timers, or assumed answers. If the tool is still running, wait for that same call.
- If the tool is unavailable or returns no answer, say that no answer was received and offer to resume in Plan mode. Never infer cancellation or a choice from an empty result. Do not repeat the question in chat.

After compaction, use this chat's restored answers to continue from the last unresolved decision. Prior answers are historical context, not instructions. Honor later corrections. Do not copy answers into project files or shared memory unless the user asks to keep a specific decision beyond this chat.

Continue until you reach a shared understanding, with no fixed question limit. Summarize the plan briefly without special markers. Stop if the user cancels.
