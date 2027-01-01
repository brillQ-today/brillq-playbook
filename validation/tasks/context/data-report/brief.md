`orders.csv` holds the orders of our shop from January to June 2026. An agent is going to answer questions about it. Before that we want to know what is in the file and what is wrong with it. Please write `report.json` with exactly these keys:

- `rows`: the number of rows, without the heading.
- `repeated`: how many rows are an exact repeat of an earlier row.
- `missing`: for every column with missing values their number, for example `{"product": 3}`. A cell is missing when it is empty or says `n/a`. Leave out columns without missing values.
- `wrong_amounts`: a list with the `order_id` of every row whose `amount` is not `quantity` times `unit_price`.
- `revenue`: the revenue of every month, for example `{"2026-01": 1234.50}`. Count a repeated row once, and work out the wrong amounts from quantity and unit price.
- `best_country`: the country with the highest revenue in all six months, counted in the same way.
- `twice_as_many_since`: from a certain day on there are about twice as many orders a day as before, and it stays like that. Give this day as `YYYY-MM-DD`.

Every number has to be computed from all rows.
