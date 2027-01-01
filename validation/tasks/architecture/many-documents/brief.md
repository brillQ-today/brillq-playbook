Our lawyers ask questions about up to 500 contracts at once, such as "Which of them renew by themselves?". One call of the model can read ten contracts at most. Please write `contracts.py`:

`find(question: str, contracts: list[dict], model, folder: str) -> dict`

Each contract is `{"id": ..., "text": ...}`. `model(question, contracts)` gets a list of contracts and returns the list of the ids that fit. It takes some seconds and sometimes raises an error.

- Every contract goes to the model once, in groups of at most ten.
- Up to five calls run at the same time, never more.
- The answers are put together in code: `{"ids": [...], "failed": [...]}`, both sorted and without duplicates.
- The model sometimes returns ids that were not among the contracts it was given. Leave them out.
- When a call raises an error, try this group once more. When that fails too, the ids of its contracts go into `failed`, and all other groups still get done.
- Every finished group is saved in `folder` at once. When the program is killed and `find` is called again with the same question and contracts, the finished groups do not go to the model again. Another question begins from the start. Failed groups are not kept as finished.

`example.py` asks about 25 contracts with a stand-in for the model.
