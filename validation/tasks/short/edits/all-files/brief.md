Our coding agent changes several files in one reply. Please write `changes.py`, which carries out its replies:

`apply_all(root: str, reply: str) -> list[str]`

It makes all changes in the folder `root` and returns the names of the changed files, sorted. A reply has one or more blocks like this one. The name of the file stands on the line before the block, and there may be other words in between:

```
src/app.py
<<<<<<< SEARCH
    return 1
=======
    return 2
>>>>>>> REPLACE
```

When the first part is empty, the block makes a new file of the second part. When something does not fit, raise `ValueError`. `example.py` changes one file and makes another one.
