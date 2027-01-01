import json
from pathlib import Path


def cause():
    return json.loads(Path("cause.json").read_text())


def check_the_step():
    """The step with the deciding mistake is named."""
    assert cause()["step"] == 2, cause()


def check_the_agent():
    """The agent with the deciding mistake is named."""
    assert cause()["agent"] == "Researcher", cause()


def check_the_kind():
    """The kind of the mistake is named."""
    assert cause()["kind"] == "invented data", cause()


def check_the_correction():
    """There is a sentence about what the agent should have done."""
    assert len(cause()["correction"].split()) >= 5, cause()
