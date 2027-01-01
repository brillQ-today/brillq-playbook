SOURCES = ["Sales of heat pumps rose by 12% in 2026.", "Two makers hold 61% of the market."]
GOOD = " ".join(["Sales rose by 12% in 2026 and two makers hold 61% of the market today."] * 5)  # 75 words
OTHER = " ".join(["In 2026 the sales of heat pumps grew by 12%, says the first source."] * 5)
SHORT = "Sales rose by 12%."


def report(*answers, sources=SOURCES):
    """Runs a report with a model that gives these answers one after the other."""
    from report import make_report
    prompts = []

    def model(prompt):
        prompts.append(prompt)
        assert len(prompts) <= len(answers), f"call {len(prompts)} of the model, {len(answers)} were to be expected"
        return answers[len(prompts) - 1]

    return make_report("heat pumps", lambda topic: list(sources), model), prompts


def check_a_good_draft_takes_two_calls():
    """A draft that is right takes two calls of the model and is returned as it is."""
    result, prompts = report(GOOD, "OK")
    assert result == {"status": "ok", "report": GOOD} and len(prompts) == 2


def check_nothing_found_costs_nothing():
    """Without sources the model is not called."""
    result, prompts = report(sources=[])
    assert result == {"status": "no sources", "report": ""} and prompts == []


def check_the_length_is_checked_in_code():
    """A draft of the wrong length is written again without asking the model what it thinks of it."""
    result, prompts = report(SHORT, GOOD, "OK")
    assert result == {"status": "ok", "report": GOOD} and len(prompts) == 3
    result, _ = report("word " * 201, GOOD, "OK")
    assert result["status"] == "ok"


def check_the_bounds_of_the_length():
    """50 words and 200 words are right, 49 and 201 are not."""
    for words in (50, 200):
        draft = " ".join(["word"] * words)
        assert report(draft, "OK")[0] == {"status": "ok", "report": draft}, words
    for words in (49, 201):
        assert len(report(" ".join(["word"] * words), GOOD, "OK")[1]) == 3, words


def check_a_problem_is_corrected_once():
    """What the model finds wrong goes into the prompt for the second draft, with the texts and the first draft."""
    result, prompts = report(GOOD, "PROBLEM: the share of 61% is given without a year", OTHER, "OK")
    assert result == {"status": "ok", "report": OTHER} and len(prompts) == 4
    for needed in (SOURCES[0], SOURCES[1], GOOD, "without a year"):
        assert needed in prompts[2], f"the prompt for the second draft lacks: {needed[:60]}"


def check_it_ends_after_four_calls():
    """A second draft that is not right either goes to a person, with the reason."""
    result, prompts = report(GOOD, "PROBLEM: no year", OTHER, "PROBLEM: still no source named")
    assert len(prompts) == 4 and (result["status"], result["report"]) == ("needs a person", OTHER)
    assert "no source named" in result["problem"] and "no year" not in result["problem"]


def check_a_second_draft_of_the_wrong_length():
    """A second draft of the wrong length goes to a person without another call."""
    result, prompts = report(GOOD, "PROBLEM: no year", SHORT)
    assert len(prompts) == 3 and (result["status"], result["report"]) == ("needs a person", SHORT) and result["problem"]


def check_the_one_who_checks_sees_only_its_part():
    """The prompt for a check holds the texts and the draft, and nothing about an earlier draft."""
    _, prompts = report(GOOD, "PROBLEM: the year is missing here", OTHER, "OK")
    assert all(part in prompts[3] for part in (*SOURCES, OTHER))
    assert GOOD not in prompts[3] and "the year is missing here" not in prompts[3]
