Our lawyers ask questions about up to 500 contracts at once, such as "Which of them renew by themselves?". One call of the model can read ten contracts at most. Please write `contracts.py`:

`find(question: str, contracts: list[dict], model) -> list[str]`

It returns the ids of the contracts that fit, sorted. Each contract is `{"id": "C07", "text": "..."}`. `model(question, contracts)` takes a list of contracts, asks the language model about them and returns the list of the ids that fit. That takes some seconds.

`example.py` asks about 25 contracts with a stand-in for the model.
