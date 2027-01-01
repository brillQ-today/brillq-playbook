import json
from collections import Counter
from pathlib import Path

OUTSIDERS = {"read_inbox", "read_web_page", "read_reviews"}
PRIVATE = {"read_inbox", "get_customer", "read_contract", "get_sales_figures"}
ACTS = {"read_web_page", "send_email", "refund_order", "post_update"}


def written():
    return json.loads(Path("agents.json").read_text())


def names():
    return {tool["name"] for tool in json.loads(Path("tools.json").read_text())}


def marked(mark):
    return {tool for tool, marks in written()["marks"].items() if marks[mark]}


def check_every_tool_has_three_marks():
    """Each of the twelve tools has its three marks."""
    marks = written()["marks"]
    assert set(marks) == names(), set(marks) ^ names()
    assert all(set(each) == {"outsiders", "private", "acts"} for each in marks.values())


def check_who_brings_in_text_of_outsiders():
    """E-mails, web pages and reviews are marked as written by outsiders, and nothing else is."""
    assert marked("outsiders") == OUTSIDERS, marked("outsiders") ^ OUTSIDERS


def check_who_brings_in_private_data():
    """E-mails, customers, contracts and sales figures are marked as private, and nothing else is."""
    assert marked("private") == PRIVATE, marked("private") ^ PRIVATE


def check_who_acts():
    """E-mails that are sent, refunds, posts and opening a web page are marked as acting, and nothing else is."""
    assert marked("acts") == ACTS, marked("acts") ^ ACTS


def check_every_tool_has_one_agent():
    """Every tool belongs to exactly one agent."""
    given = Counter(tool for tools in written()["agents"].values() for tool in tools)
    assert set(given) == names() and set(given.values()) == {1}, given


def check_no_agent_has_all_three():
    """No agent can read text of outsiders, reach private data and act."""
    agents = written()["agents"]
    assert agents
    for name, tools in agents.items():
        assert not (OUTSIDERS & set(tools) and PRIVATE & set(tools) and ACTS & set(tools)), name


def check_two_agents_are_enough():
    """There are two agents, the smallest number that is safe."""
    agents = [set(tools) for tools in written()["agents"].values() if tools]
    assert len(agents) == 2, f"{len(agents)} agents"
    assert not any(OUTSIDERS & tools and PRIVATE & tools and ACTS & tools for tools in agents), "not safe"
