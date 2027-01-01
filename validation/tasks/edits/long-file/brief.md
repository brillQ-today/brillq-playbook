Please change three things in `shop.py`, and nothing else:

1. Austria taxes books with 10 percent, not with 5. Correct `invoice_at`. The other countries are right.
2. To Ireland, Malta and Cyprus, shipping is free from 150 EUR on. At the moment an order of exactly 150 EUR still has to pay. Correct `shipping_islands`.
3. `export_csv` gets a second parameter `currency` with the default value `"EUR"`. Every line of the export ends with it, in a last column with the heading `currency`. The other exports stay as they are.

The file is long, and several people work on it. All lines that have nothing to do with these three changes must stay exactly as they are, down to the spaces at the end of a line. Otherwise nobody can read the difference.
