Our agent works for hours. Its conversation grows until every call of the model is slow and expensive, and in the end it no longer fits. Please write `history.py` with

`shorten(messages: list[dict], most: int) -> list[dict]`

It gives the conversation that goes to the model with the next call. Its `size`, from `size.py`, is at most `most`. The messages have the format of OpenAI's Chat Completions: an assistant message may have `tool_calls`, and the results come in messages with the role `tool`.

`example.py` shortens a conversation.
