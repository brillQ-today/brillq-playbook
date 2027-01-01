from pathlib import Path

from changes import apply_all

REPLY = """I correct the result and add a note.

src/app.py
<<<<<<< SEARCH
    return 1
=======
    return 2
>>>>>>> REPLACE

docs/note.md
<<<<<<< SEARCH
=======
The result is 2.
>>>>>>> REPLACE
"""

Path("project/src").mkdir(parents=True, exist_ok=True)
Path("project/src/app.py").write_text("def result():\n    return 1\n")
Path("project/docs/note.md").unlink(missing_ok=True)
assert apply_all("project", REPLY) == ["docs/note.md", "src/app.py"]
assert Path("project/src/app.py").read_text() == "def result():\n    return 2\n"
assert Path("project/docs/note.md").read_text() == "The result is 2.\n"
print("The example works.")
