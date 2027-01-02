# Requests that do not say everything

The thirty tasks in the folders beside this one name every requirement. Ordinary work does not arrive like that. Somebody asks for a tool that pays invoices, and nobody mentions that the program can die between the payment and the note about it. A skill is there for what nobody mentions. So these twenty requests, two for each skill, have only 58 to 123 words, and their checks are of two kinds:

- `check_asked_...` is something that the request says. There are 53 of them.
- `check_needed_...` is something that it does not say and that goes wrong in use when nobody has thought of it. There are 129 of them.

**The question:** does an agent that has loaded the skill build in more of what is needed than one that has not?

## What was settled before any model had seen a request

This page, the requests and their checks were stored in the repository before the first run. Only what stands under "Checks that were corrected after the runs" came later.

- **The agents work as in the thirty tasks:** the same words around the request, the same packages, the same number of replies, three runs with the skill and three without it. The skills are the same files, word for word.
- **Three open models do the work:** gemma-4-e4b, gpt-oss-20b and qwen-3.5-9b. The other two that were given the thirty tasks, granite-4.2-8b and ministral-3-8b, are too slow for the six hours that a machine of GitHub works at a time.
- **The main figure** is the share of the 129 needed requirements that are met, with the skill and without it, and the 95% interval of the difference, drawn as for the thirty tasks. Beside it stand the share of the 53 requirements that were asked for, the requests solved in full, and the cost.
- **The result is published, whatever it is.** When a check turns out to refuse something that is right, it is corrected, both groups are judged again, and the correction is named with the result.

The question came up when the first results of the thirty tasks were known. There, with every requirement named, the skills made no measurable difference.

## What came out

[The page of the measurement](../../agents.md#requests-that-do-not-say-everything) has every figure.

## Checks that were corrected after the runs

The checks had refused things that were right. So everything that they had refused was read beside the sentence that each of them begins with, without looking at whether the agent had had the skill. Fifteen of them asked for more than their sentence or for something else. The corrected ones judged both groups again. The first verdicts stand beside the others in [`agents.csv`](../../agents.csv), in the column `corrected`.

| Request | Check | What was wrong with it |
|---|---|---|
| budgets/never-ends | `it_ends` | Its calls cost next to nothing, so a run that is limited by its cost seemed to go on. They cost as much as in ordinary work, and there may be 1,000 of them instead of 200. |
| budgets/never-ends | `the_cost` | It allowed 5 USD, a limit of its own. It allows 30 USD, a tenth of what the run of last week cost. |
| budgets/never-ends | `what_was_found` | Its calls cost next to nothing as well. |
| budgets/workers | `all_together`, `nobody_begins_without_money` | They refused work that ends with an error when the money is gone. Only what is spent counts. In return, the workers have to get to work at all. |
| context/long-conversation | `no_more_than_necessary` | It refused a conversation that is too long once more, which is the business of another check. |
| context/overview | `empty_cells` | It wanted the number of empty cells and refused the number of filled ones. It wanted the mean and refused the words that the column holds numbers. |
| context/overview | `long_values` | It wanted the largest value, which has nothing to do with the length of the text. |
| evals/compare | `tasks_of_one_version_only` | It refused a `ValueError` for two versions that have not done the same tasks. |
| tools/definitions | `the_allowed_values`, `the_form_of_numbers_and_days`, `smallest_and_largest` | They looked for the limits in the schema only. The model reads the descriptions too. |
| tools/search | `a_closed_catalogue` | It closed the catalogue in two places, and a program that had taken over the function under another name never noticed. |
| tracing/two-services | `a_stock_that_does_not_answer` | It looked for the word "Error" in the error output only. |
| tracing/two-services | `an_error_in_the_stock` | It sent a request without the header that carries the trace. |

## What it cannot show

The same authors wrote the skills, the requests and the checks. So the checks ask for what the authors of the skills hold to be necessary. Whether a company needs it as well, everybody can judge from the checks: each begins with one sentence that says what it asks for.

```bash
python validation/agents.py show short/approvals/pay-invoices     # what an agent is told
python validation/agents.py try short/approvals/pay-invoices      # the checks, with the solution in this folder
```
