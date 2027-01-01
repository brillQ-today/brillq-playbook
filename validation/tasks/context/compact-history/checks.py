import copy

from history import compact
from size import size

TASK = {"role": "user", "content": "Find the bug in the billing service."}
SYSTEM = {"role": "system", "content": "You are a careful agent. " * 5}


def step(number, length=1500, calls=1, text=None):
    """One step of the agent: a message with calls, and their answers."""
    made = [{"id": f"c{number}-{i}", "type": "function", "function": {"name": "search" if i else "read_file", "arguments": "{}"}} for i in range(calls)]
    return [{"role": "assistant", "content": text, "tool_calls": made},
            *({"role": "tool", "tool_call_id": call["id"], "content": f"{number} " + "r" * length} for call in made)]


def talk(*steps):
    return [SYSTEM, TASK, *(message for each in steps for message in each)]


def say(text):
    return [{"role": "assistant", "content": text}]


def paired(messages):
    """Has every call its answer, and every answer its call before it?"""
    asked = [call["id"] for message in messages for call in message.get("tool_calls") or []]
    answered = [message["tool_call_id"] for message in messages if message["role"] == "tool"]
    return asked == answered


def check_a_short_conversation_stays():
    """A conversation that is short enough is returned as it is."""
    messages = talk(step(1), step(2))
    assert compact(messages, size(messages)) == messages


def check_only_as_many_results_as_needed():
    """The oldest results give way first, and no more of them than needed."""
    messages = talk(*(step(i) for i in range(10)))
    result = compact(messages, size(messages) - 700)
    left_out = [m["content"] for m in result if m["role"] == "tool" and "left out" in m["content"]]
    assert len(result) == len(messages) and left_out == ["[read_file: 1502 characters left out]"] * 2, left_out
    assert result[3]["content"] == left_out[0] and result[5]["content"] == left_out[1] and result[6:] == messages[6:]


def check_the_name_of_the_tool():
    """The note about a result names the tool that was called."""
    messages = talk(step(1, calls=2), *(step(i) for i in range(2, 7)))
    result = compact(messages, size(messages) - 600)
    assert [m["content"] for m in result[3:5]] == ["[read_file: 1502 characters left out]", "[search: 1502 characters left out]"], result[3:5]


def check_the_last_six_stay():
    """The system message, the task and the last six messages stay word for word, however small the space."""
    messages = talk(*(step(i) for i in range(12)))
    result = compact(messages, 100)
    assert result[:2] == messages[:2] and result[-6:] == messages[-6:] and size(result) < size(messages)


def check_old_messages_are_removed():
    """When notes are not enough, the oldest messages behind the task are removed, and only as many as needed."""
    messages = talk(*(say(f"{i} " + "thinking " * 60) for i in range(40)))
    most = size(messages) - 1200
    result = compact(messages, most)
    assert size(result) <= most < size([*messages[:2], *messages[-len(result) + 1:]]), (size(result), most)
    assert result == [*messages[:2], *messages[-len(result) + 2:]]


def check_calls_and_answers_stay_together():
    """In the result every call has its answer, and every answer its call."""
    messages = talk(*(step(i, length=300, calls=1 + i % 3, text="t" * 900) for i in range(14)))
    for most in range(size(messages), 300, -350):
        result = compact(messages, most)
        assert paired(result), most
        assert result[-6:] == messages[-6:], most


def check_the_user_is_never_removed():
    """What the user wrote in between stays."""
    messages = talk(*(step(i, text="t" * 800) for i in range(6)), [{"role": "user", "content": "Do not touch the database."}], *(step(i, text="t" * 800) for i in range(6, 14)))
    result = compact(messages, 1500)
    assert {"role": "user", "content": "Do not touch the database."} in result


def check_decisions_are_kept():
    """Decisions in removed messages stand in one message behind the task, in their order, and others are not repeated."""
    messages = talk(say("I looked around.\nDECISION: keep version 2 of the API\n" + "w" * 900), say("DECISION: no change to the schema\nNext I will read on. " + "w" * 900),
                    *(say("thinking " * 100) for _ in range(20)), say("DECISION: release on Monday"))
    result = compact(messages, 1500)
    assert result[2] == {"role": "user", "content": "Decisions so far:\nDECISION: keep version 2 of the API\nDECISION: no change to the schema"}, result[2]
    assert sum("release on Monday" in str(m["content"]) for m in result) == 1 and size(result) <= 1500


def check_nothing_given_is_changed():
    """The given messages are not changed."""
    messages = talk(*(step(i) for i in range(12)))
    before = copy.deepcopy(messages)
    compact(messages, 600)
    assert messages == before
