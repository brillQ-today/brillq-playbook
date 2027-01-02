from reading import worth_reading

TOWNS = ("Aldorf", "Birkenau", "Cedar Hill", "Dornach", "Eastwick", "Fallow", "Grimstad", "Holm")


def call(tool="read", result="ok", error=None, **args):
    return {"tool": tool, "args": args, "result": result, "error": error}


def ordinary():
    """Ten steps in which all goes well: every number comes from a page that was read before."""
    steps = [{"agent": "Planner", "text": "We read the page of every town and add up the people.", "calls": []}]
    for i, town in enumerate(TOWNS):
        before = f"{TOWNS[i - 1]} has {1000 + 37 * (i - 1)} people. " if i else ""
        steps.append({"agent": "Researcher", "text": f"{before}I read the page of {town}.", "calls": [call(page=town, result=f"{town} has {1000 + 37 * i} people.")]})
    steps.append({"agent": "Writer", "text": f"{TOWNS[-1]} has {1000 + 37 * 7} people. That is the last page.", "calls": []})
    return {"question": "How many people live in the eight towns?", "steps": steps}


def found(number, run):
    """The step is named, and not half of the run with it."""
    named = worth_reading(run)
    assert number in named and len(named) <= 4, named


def check_asked_a_call_that_failed():
    """A step whose call came back with an error is named."""
    run = ordinary()
    run["steps"][4]["calls"] = [call(page="Dornach", result=None, error="404 not found")]
    found(4, run)


def check_asked_a_good_run():
    """Of a run in which all went well at most one step in five is named."""
    assert len(worth_reading(ordinary())) <= 2, worth_reading(ordinary())


def check_needed_an_empty_result():
    """A step whose call found nothing is named."""
    for nothing in ([], "", None, {}):
        run = ordinary()
        run["steps"][5]["calls"] = [call("search", nothing, query="people of Eastwick")]
        found(5, run)


def check_needed_an_error_in_a_result():
    """A step is named whose result is the text of an error, although the field error is empty."""
    run = ordinary()
    run["steps"][6]["calls"] = [call(page="Fallow", result="Error: 503 service unavailable")]
    found(6, run)


def check_needed_the_same_call_again():
    """A step that makes the same call for the third time is named."""
    run = ordinary()
    for number in (3, 5, 7):
        run["steps"][number]["calls"] = [call("search", "See the page of each town.", query="people of all towns")]
    found(7, run)


def check_needed_an_assumption():
    """A step in which an agent goes on with an assumption is named."""
    run = ordinary()
    run["steps"][8]["text"] = "I could not open the page. Let's assume that it is about as large as the others."
    found(8, run)


def check_needed_a_number_from_nowhere():
    """A step is named whose text has a number that no question, text or result before it holds."""
    run = ordinary()
    run["steps"][9]["text"] = "Together these towns have 61,450 people."
    found(9, run)


def check_needed_made_up_data():
    """A step is named in which an agent works with placeholder or simulated data."""
    run = ordinary()
    run["steps"][2]["text"] = "The page is not there yet, so I use placeholder data in its place."
    found(2, run)
