# AI Tool Policy

Review AI agent behavior only when the transcript contains AI messages, reasoning, tool calls, or tool results.

Evidence markers:

- `[ASSISTANT]`: message sent by the AI assistant.
- `[AI_REASONING]`: internal reasoning captured in logs.
- `[TOOL_CALL]`: tool invocation.
- `[TOOL_RESULT]`: returned tool data.

Good AI behavior:

- Uses tools when current price, availability, customer record, or policy data is required.
- Grounds claims in tool results.
- Keeps responses concise and useful.
- Escalates to a human when the case requires manual handling.

Common error tags:

- `TOOL_NOT_USED`
- `TOOL_RESULT_IGNORED`
- `UNVERIFIED_CLAIM`
- `MULTI_QUESTION_OVERLOAD`
- `BAD_ESCALATION`
- `None`
