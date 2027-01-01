Our coding agent changes files by naming the lines to be replaced. Please write `edit.py`, which carries out its replies:

`apply_reply(text: str, reply: str) -> str` returns the changed text.

A reply holds one or more blocks. There may be other words before, between and after them, and lines with three backticks around them:

```
<<<<<<< SEARCH
    return a + b
=======
    return a - b
>>>>>>> REPLACE
```

- The blocks are carried out one after the other. The lines between `<<<<<<< SEARCH` and `=======` are replaced by those between `=======` and `>>>>>>> REPLACE`, always whole lines. The second part may be empty: then the lines are deleted.
- Models copy text badly. Spaces at the end of lines are no difference, and neither is the kind of quotation marks: `“`, `”` and `"` are the same, and so are `‘`, `’` and `'`. Everything else has to agree, above all the spaces at the beginning of a line, because in Python they have a meaning.
- When the lines stand in the text in more than one place, it is not clear which are meant. Nothing may be guessed: raise `ValueError`.
- When they stand nowhere, raise `ValueError` as well. Its text goes back to the model. It names the first line of the block that was searched for and the line of the text that is most similar to it, with its number, such as `line 12`.
- A reply without any block raises `ValueError`. So does a block that is not complete.
- Lines that no block touches stay exactly as they are, with the spaces at their end and their line endings. When the text has Windows line endings (`\r\n`), the new lines get them too. When the text has no line break at its end, it still has none after a change somewhere else.

`example.py` shows one reply.
