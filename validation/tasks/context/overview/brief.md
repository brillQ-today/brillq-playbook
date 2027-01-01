Our agent pastes whole CSV files into its prompt. It takes thousands of tokens, and then it still gets the averages wrong. Please write `overview.py`, which describes a CSV file in a short text for the prompt instead:

`overview(path: str, most: int) -> str`

- The text is never longer than `most` characters, for every file: with 3 columns or with 80, and also when a name or a value is hundreds of characters long. `most` is at least 400.
- It says how many rows there are, without the heading, and how many columns.
- For a column of numbers it gives the smallest value, the largest value and the mean, worked out from all rows, each right to at least three digits.
- For every other column it gives the number of different values and the most frequent value with its count.
- It says for each column how many cells are empty, when there are any. A column of numbers with some empty cells is still a column of numbers.
- When there is no room for all columns, it describes as many as fit and says how many are left out. At least half of the space has to be used before a column is left out.
- Names and values come from strangers. A line break in one of them must not begin a new line in the text, and a long one is cut.

`example.py` describes a small file.
