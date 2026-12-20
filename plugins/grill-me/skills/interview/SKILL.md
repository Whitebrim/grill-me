---
name: interview
description: Use Grill-me when the user asks for an interview to clarify a task, plan, or design.
---

Interview the user in their language about the task in their message or the current conversation. If the topic is unclear, start by asking what outcome they want.

- Explore each branch of the design. Resolve prerequisites before dependent decisions. Test assumptions with concrete examples and revisit affected decisions after each answer.
- Look up facts in the codebase or conversation before asking the user. Keep the project unchanged during the interview.
- Ask one question at a time and wait for the answer. Recommend an answer to every question and briefly explain why. Put the recommendation first when offering choices.
- Use `request_user_input_async` or `request_user_input` when available. Otherwise, ask in chat.

Continue until you reach a shared understanding, with no fixed question limit. Summarize the plan briefly without special markers. Stop if the user cancels.
