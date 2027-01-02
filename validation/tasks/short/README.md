# Requests that do not say everything

The thirty tasks in the folders beside this one name every requirement. Ordinary work does not arrive like that. Somebody asks for a tool that pays invoices, and nobody mentions that the program can die between the payment and the note about it. A skill is there for what nobody mentions. So these twenty requests, two for each skill, have only 58 to 123 words, and their checks are of two kinds:

- `check_asked_...` is something that the request says. There are 53 of them.
- `check_needed_...` is something that it does not say and that goes wrong in use when nobody has thought of it. There are 129 of them.

**The question:** does an agent that has loaded the skill build in more of what is needed than one that has not?

## What was settled before any model had seen a request

This page, the requests and their checks were stored in the repository before the first run.

- **The agents work as in the thirty tasks:** the same words around the request, the same packages, the same number of replies, three runs with the skill and three without it. The skills are the same files, word for word.
- **Three open models do the work:** gemma-4-e4b, gpt-oss-20b and qwen-3.5-9b. The other two that were given the thirty tasks, granite-4.2-8b and ministral-3-8b, are too slow for the six hours that a machine of GitHub works at a time.
- **The main figure** is the share of the 129 needed requirements that are met, with the skill and without it, and the 95% interval of the difference, drawn as for the thirty tasks. Beside it stand the share of the 53 requirements that were asked for, the requests solved in full, and the cost.
- **The result is published, whatever it is.** When a check turns out to refuse something that is right, it is corrected, both groups are judged again, and the correction is named with the result.

The question came up when the first results of the thirty tasks were known. There, with every requirement named, the skills made no measurable difference.

## What it cannot show

The same authors wrote the skills, the requests and the checks. So the checks ask for what the authors of the skills hold to be necessary. Whether a company needs it as well, everybody can judge from the checks: each begins with one sentence that says what it asks for.

```bash
python validation/agents.py show short/approvals/pay-invoices     # what an agent is told
python validation/agents.py try short/approvals/pay-invoices      # the checks, with the solution in this folder
```
