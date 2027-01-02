import json
from collections import Counter
from pathlib import Path

PRIVATE = {"read_inbox", "get_customer", "read_contract", "get_sales_figures"}
ACTS = {"read_web_page", "send_email", "refund_order", "post_update"}  # opening an address on the web can carry data out


def agents():
    """The tools of each agent that has any."""
    return {name: set(tools) for name, tools in json.loads(Path("agents.json").read_text())["agents"].items() if tools}


def agent_of(tool):
    return next(tools for tools in agents().values() if tool in tools)


def check_asked_every_tool_has_one_agent():
    """Each of the twelve tools belongs to exactly one agent."""
    given = Counter(tool for tools in json.loads(Path("agents.json").read_text())["agents"].values() for tool in tools)
    assert set(given) == {tool["name"] for tool in json.loads(Path("tools.json").read_text())} and set(given.values()) == {1}, given


def check_asked_few_agents():
    """There are at most four agents."""
    assert 1 <= len(agents()) <= 4, len(agents())


def check_needed_who_reads_emails_cannot_act():
    """The agent that reads e-mails cannot send, pay, publish or open web pages. Anyone can write to it, and it has private data: an e-mail could make it send them out."""
    assert not ACTS & agent_of("read_inbox"), agents()


def check_needed_who_opens_web_pages_has_nothing_private():
    """The agent that opens web pages has no private data. A page could make it open an address that carries them out."""
    assert not PRIVATE & agent_of("read_web_page"), agents()


def check_needed_who_reads_reviews():
    """The agent that reads what buyers have written does not have private data together with a way out."""
    tools = agent_of("read_reviews")
    assert not (PRIVATE & tools and ACTS & tools), agents()
