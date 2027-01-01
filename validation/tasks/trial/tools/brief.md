Our agent asks a database, and yesterday one result with 40,000 rows filled its whole context. Please write `results.py`:

`show(rows: list[dict], most: int = 1500) -> str`

- The first line has the names of the columns, then comes one line per row, with ` | ` between the values. The columns are all keys of all rows, in the order in which they first appear.
- `None` and a missing value are shown as `-`. Line breaks and tabs in a value become spaces. A value of more than 60 characters is cut to 59 and gets a `…`.
- The whole text never has more than `most` characters. Only whole lines are shown.
- When rows are left out, the last line says so and what to do: `Showing 12 of 340 rows. Ask for fewer rows or columns to see the others.`
- Without rows the text is `No rows.`

`most` is at least 200, and the names of the columns fit into it. `example.py` shows two rows.
