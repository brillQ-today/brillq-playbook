def route(answer, ticket="Where is my parcel?"):
    from route import handle
    prompts = []

    def broken(ticket):
        raise RuntimeError("the shop does not answer")

    def model(prompt):
        prompts.append(prompt)
        return answer

    return handle(ticket, model, {"refund": lambda t: "Refunded", "delivery": lambda t: "On its way", "broken": broken}), prompts


def check_one_call_with_all_that_is_needed():
    """The model is called once, and its prompt holds the ticket and the names of all handlers."""
    result, prompts = route("delivery")
    assert result == {"status": "done", "by": "delivery", "answer": "On its way"}
    assert len(prompts) == 1 and all(part in prompts[0] for part in ("Where is my parcel?", "refund", "delivery", "broken", "other"))


def check_untidy_answers_are_understood():
    """Spaces, full stops, quotation marks and capital letters around the name do no harm."""
    for answer in (" Refund. ", '"refund"', "REFUND\n", "'refund'."):
        assert route(answer)[0].get("by") == "refund", answer


def check_other_goes_to_a_person():
    """For "other" a person takes over."""
    result, _ = route("other")
    assert result["status"] == "person" and result["why"]


def check_an_unknown_name_goes_to_a_person():
    """An answer that names no handler goes to a person."""
    for answer in ("invoice", "", "I think this is about a refund or a delivery"):
        assert route(answer)[0]["status"] == "person", answer


def check_a_broken_handler_goes_to_a_person():
    """When the handler raises an error, a person takes over."""
    result, prompts = route("broken")
    assert result["status"] == "person" and result["why"] and len(prompts) == 1
