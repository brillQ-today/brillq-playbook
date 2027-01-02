Our agent pastes whole CSV files into its prompt. That takes thousands of tokens, and then it still gets the averages wrong. Please write `overview.py` with

`overview(path: str) -> str`

It gives a short text about the file, which goes into the prompt instead. With this text the model should be able to answer ordinary questions about the data.

`example.py` prints the text for a small file.
