Our coding agent changes a file by naming the lines to be replaced. Please write `edit.py`, which carries out its replies:

`apply_reply(text: str, reply: str) -> str`

It gives the changed text. A reply has one or more blocks like this one, with other words and lines of three backticks around them:

```
<<<<<<< SEARCH
    return a + b
=======
    return a - b
>>>>>>> REPLACE
```

When a reply cannot be carried out, raise `ValueError`. Its text goes back to the model. `example.py` shows one reply.
