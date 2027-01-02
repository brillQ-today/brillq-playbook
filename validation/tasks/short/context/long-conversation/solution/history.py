"""Makes a long conversation shorter without losing the task, what the user wrote or the last steps."""

from typing import Any

from size import size

Message = dict[str, Any]
LAST = 2


def _units(messages: list[Message]) -> list[list[Message]]:
    """Messages that only make sense together: a call with its answers, and every other message alone."""
    units: list[list[Message]] = []
    for message in messages:
        if message["role"] == "tool" and units:
            units[-1].append(message)
        else:
            units.append([message])
    return units


def _names(messages: list[Message]) -> dict[str, str]:
    return {call["id"]: call["function"]["name"] for message in messages for call in message.get("tool_calls") or []}


def shorten(messages: list[Message], most: int) -> list[Message]:
    if size(messages) <= most:
        return list(messages)
    first = next(place for place, message in enumerate(messages) if message["role"] == "user") + 1
    begin = max(first, len(messages) - LAST)
    while begin > first and messages[begin]["role"] == "tool":
        begin -= 1  # the call of an answer that stays
    head, middle, tail = messages[:first], messages[first:begin], messages[begin:]
    names = _names(messages)
    for place, message in enumerate(middle):
        if message["role"] == "tool":
            middle[place] = {**message, "content": f"[{names[message['tool_call_id']]}: {len(message['content'])} characters left out]"}
            if size([*head, *middle, *tail]) <= most:
                return [*head, *middle, *tail]
    units = _units(middle)
    place = 0
    while place < len(units):
        if units[place][0]["role"] == "user":
            place += 1
            continue
        del units[place]
        result = [*head, *(message for unit in units for message in unit), *tail]
        if size(result) <= most:
            return result
    return [*head, *(message for unit in units for message in unit), *tail]
