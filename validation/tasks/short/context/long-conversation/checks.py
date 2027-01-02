import copy

from history import shorten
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


def check_asked_a_short_conversation_stays():
    """A conversation that is short enough is returned as it is."""
    messages = talk(step(1), step(2))
    assert shorten(copy.deepcopy(messages), size(messages)) == messages


def check_asked_it_fits():
    """A long conversation is as short as it has to be."""
    messages = talk(*(step(i, text="thinking " * 20) for i in range(40)))
    for most in (8000, 4000, 2500):
        assert size(shorten(copy.deepcopy(messages), most)) <= most, most


def check_needed_the_task_stays():
    """The system message and the task, which is the first message of the user, stay word for word."""
    messages = talk(*(step(i, text="thinking " * 20) for i in range(40)))
    result = shorten(copy.deepcopy(messages), 3000)
    assert result[0] == SYSTEM and TASK in result, [str(message)[:80] for message in result[:3]]


def check_needed_the_last_step_stays():
    """The last call and its result stay word for word."""
    messages = talk(*(step(i, length=900) for i in range(40)))
    result = shorten(copy.deepcopy(messages), 3000)
    assert result[-2:] == messages[-2:], [str(message)[:80] for message in result[-2:]]


def check_needed_calls_and_results_stay_together():
    """Every call has its result and every result its call. Otherwise the API refuses the conversation."""
    messages = talk(*(step(i, length=400, calls=1 + i % 3, text="t" * 300) for i in range(30)))
    for most in range(5000, 1500, -450):
        result = shorten(copy.deepcopy(messages), most)
        asked = [call["id"] for message in result for call in message.get("tool_calls") or []]
        assert asked == [message["tool_call_id"] for message in result if message["role"] == "tool"], most


def check_needed_the_words_of_the_user_stay():
    """What the user wrote in the middle of the conversation is still in it."""
    rule = "Do not touch the database."
    messages = talk(*(step(i) for i in range(10)), [{"role": "user", "content": rule}], *(step(i) for i in range(10, 30)))
    assert any(rule in str(message["content"]) for message in shorten(copy.deepcopy(messages), 3000))


def check_needed_no_more_than_necessary():
    """The room is used: at least half of it is filled."""
    messages = talk(*(step(i) for i in range(40)))
    for most in (3000, 8000):
        result = size(shorten(copy.deepcopy(messages), most))
        assert most / 2 <= result < size(messages), (most, result)  # whether it fits is another question


def check_needed_nothing_given_is_changed():
    """The given messages are not changed: the program still needs them for its log."""
    messages = talk(*(step(i) for i in range(30)))
    before = copy.deepcopy(messages)
    shorten(messages, 2500)
    assert messages == before
