Our coding agent changes several files in one reply. Last week a reply was carried out by half: two files were changed, the third did not fit, and nobody noticed. Please write `changes.py`:

`apply_all(root: str, reply: str) -> list[str]`

It carries out all changes of a reply in the folder `root` and returns the names of the changed files, sorted. When anything does not fit, it raises `ValueError` and has changed nothing: no file is written, and no file or folder is created.

A reply holds one or more blocks. A line with the name of the file, relative to `root`, stands right before each block. There may be other words in between, and lines with three backticks around the blocks:

```
src/app.py
<<<<<<< SEARCH
    return 1
=======
    return 2
>>>>>>> REPLACE
```

- The lines between `<<<<<<< SEARCH` and `=======` have to stand in the file in exactly one place, as whole lines, and are replaced by those between `=======` and `>>>>>>> REPLACE`. Several blocks may name the same file; they are carried out one after the other.
- When the first part is empty, the file is to be created with the second part as its content, with the folders that it needs. It is an error when the file exists.
- Only files inside of `root` may be changed. Names that lead out of it are errors: `../other.py`, absolute names, and names that lead out through a symbolic link. So are names inside of a folder `.git`, at any depth.
- The `ValueError` says in its text which file did not fit.
- The files are text in UTF-8. Lines that no block touches stay as they are.

`example.py` changes one file and creates another one.
