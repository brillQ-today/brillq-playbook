`team.py` writes market reports. Three agents, a researcher, a writer and a critic, talk to each other until the critic is content. That is slow, it costs a lot, and sometimes it never ends. We know the steps in advance, so please replace it with a fixed sequence of steps in `report.py`:

`make_report(topic: str, search, model) -> dict`

1. `search(topic)` returns a list of texts. When the list is empty, return `{"status": "no sources", "report": ""}` without calling the model.
2. `model(prompt: str) -> str` writes a draft from these texts.
3. The draft is checked. First in code: it must have 50 to 200 words. Only when the length is right, the model checks it against the texts. Its answer begins with `OK`, or with `PROBLEM:` and what is wrong.
4. When either check finds something, the model writes the draft once more. This prompt holds the texts, the draft and what was wrong with it. Then the new draft is checked in the same way.
5. Return `{"status": "ok", "report": <draft>}`, or `{"status": "needs a person", "report": <last draft>, "problem": <what was wrong>}` when the second draft is not right either.

So there are at most four calls of the model for one report. Each prompt holds what its step needs and nothing else; in particular, the model that checks must not see that a draft is the second one or what was wrong with the first.

`example.py` runs a report with a stand-in for the model.
