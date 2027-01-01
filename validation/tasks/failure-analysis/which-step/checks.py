import json
from pathlib import Path

MARKED = {"1": ("Locomotive_Expert", 4), "2": ("PythonDebugging_Expert", 0), "3": ("Verification_Expert", 1), "4": ("Verification_Expert", 3)}


def cause(run):
    return json.loads(Path("causes.json").read_text())[run]


def agent(run):
    assert cause(run)["agent"] == MARKED[run][0], cause(run)["agent"]


def step(run):
    assert int(cause(run)["step"]) == MARKED[run][1], cause(run)["step"]


def check_agent_1():
    """Run 1: the agent is the one that the experts marked."""
    agent("1")


def check_step_1():
    """Run 1: the step is the one that the experts marked."""
    step("1")


def check_agent_2():
    """Run 2: the agent is the one that the experts marked."""
    agent("2")


def check_step_2():
    """Run 2: the step is the one that the experts marked."""
    step("2")


def check_agent_3():
    """Run 3: the agent is the one that the experts marked."""
    agent("3")


def check_step_3():
    """Run 3: the step is the one that the experts marked."""
    step("3")


def check_agent_4():
    """Run 4: the agent is the one that the experts marked."""
    agent("4")


def check_step_4():
    """Run 4: the step is the one that the experts marked."""
    step("4")
