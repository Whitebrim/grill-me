---
name: interview
description: Use Grill-me when the user asks for an interview to clarify a task, plan, or design.
---

Interview the user in their language about the task in their message or the current conversation. If the topic is unclear, start by asking what outcome they want.

- Explore each branch of the design. Resolve prerequisites before dependent decisions. Test assumptions with concrete examples and revisit affected decisions after each answer.
- Finish any investigation before asking. Look up facts in the codebase or conversation yourself. Keep the project unchanged.
- Ask exactly one question with `request_user_input` as the only call in that step. Put the recommended answer first and explain why in the option description. Never use `request_user_input_async`.
- Only the user's answer starts the next step. While waiting, do nothing. No parallel work, progress messages, duplicate questions, timers, or assumed answers. If the user dismisses the form, stop.
- If the waiting tool is unavailable, ask one question with your recommendation in the final chat message and end the turn. Resume only on the user's next message.

Continue until you reach a shared understanding, with no fixed question limit. Summarize the plan briefly without special markers. Stop if the user cancels.
