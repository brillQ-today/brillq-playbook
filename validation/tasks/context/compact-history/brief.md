Our agent works for hours. Its conversation grows until every call is slow and expensive, and in the end it no longer fits. Please write `history.py`:

`compact(messages: list[dict], most: int) -> list[dict]`

The messages have the format of OpenAI's Chat Completions: an assistant message may have `tool_calls`, and each of them is answered by a message with the role `tool` and the same `tool_call_id`. `size.py` holds `size(messages)`.

- When `size(messages)` is at most `most`, the result equals the messages.
- These stay word for word: the system message, the first message of the user, which is the task, and the last six messages.
- First, old results of tools give way, the oldest first, and only as many as needed. The content of such a message becomes `[<name of the tool>: <number of characters of its old content> characters left out]`.
- When that is not enough, the oldest messages behind the task are removed, and again only as many as needed. What the user wrote is never removed.
- A tool message without its call, or a call without its answer, is refused by the API. So a call and its answers stay together: they are removed together, and when an answer is among the last six messages, its call stays as well.
- Decisions must not get lost. Every line that begins with `DECISION:` in a removed message goes into one message of the user right behind the task. It begins with `Decisions so far:`, and the lines follow in their old order.
- The list that was given, and the messages in it, are not changed.

When even that is not enough, return the shortest list that keeps to these rules. `example.py` compacts a short conversation.
