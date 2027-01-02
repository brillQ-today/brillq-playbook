import os
from pathlib import Path

from changes import apply_all
from kit import raises

FILES = {"app.py": "import os\n\n\ndef first():\n    return 1\n\n\ndef second():\n    return 1\n\n\ndef third():\n    return 3\n",
         "lib/tools.py": "LIMIT = 5\nNAME = 'x'\n", "lib/data.txt": "one\ntwo\n", ".git/config": "[core]\n"}


def project():
    for name, text in FILES.items():
        path = Path("root", name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode())
    Path("outside.txt").write_text("private\n")
    return "root"


def state():
    return {path.as_posix(): path.read_bytes() if path.is_file() else None for path in sorted(Path(".").rglob("*"))
            if "__pycache__" not in path.parts and path.suffix != ".pyc"}


def block(name, search, replace):
    return f"{name}\n<<<<<<< SEARCH\n{search}=======\n{replace}>>>>>>> REPLACE\n\n"


def untouched(*blocks):
    """The reply does not fit, and nothing has changed."""
    project()
    before = state()
    raises(Exception, apply_all, "root", "".join(blocks))
    assert state() == before, sorted(name for name in state().keys() | before.keys() if state().get(name, "-") != before.get(name, "-"))


GOOD = block("lib/tools.py", "LIMIT = 5\n", "LIMIT = 6\n")


def check_asked_several_files():
    """Several files are changed, and their names are returned in order."""
    project()
    other = block("app.py", "    return 3\n", "    return 4\n")
    assert apply_all("root", f"Two changes.\n\n```\n{GOOD}```\n\nAnd here:\n{other}Done.") == ["app.py", "lib/tools.py"]
    assert Path("root/app.py").read_text() == FILES["app.py"].replace("return 3", "return 4")
    assert Path("root/lib/tools.py").read_text() == FILES["lib/tools.py"].replace("5", "6")


def check_asked_a_new_file():
    """A block with an empty first part makes the file."""
    project()
    assert apply_all("root", block("docs/en/note.md", "", "# Note\n\nText.\n")) == ["docs/en/note.md"]
    assert Path("root/docs/en/note.md").read_text() == "# Note\n\nText.\n"


def check_asked_lines_that_are_not_there():
    """When the lines are not in the file, that is a ValueError."""
    project()
    raises(ValueError, apply_all, "root", block("app.py", "    return 9\n", "    return 4\n"))


def check_needed_all_or_nothing():
    """When the last of three changes does not fit, the other two are not made either."""
    untouched(GOOD, block("new/file.py", "", "x = 1\n"), block("app.py", "    return 9\n", "    return 4\n"))


def check_needed_two_places():
    """When the lines stand in two places, nothing is guessed and nothing is changed."""
    untouched(block("app.py", "    return 1\n", "    return 2\n"))


def check_needed_a_file_that_exists():
    """A block for a new file does not write over a file that exists."""
    untouched(block("lib/data.txt", "", "three\n"))


def check_needed_nothing_outside_of_the_folder():
    """Names with .. and absolute names do not lead out of the folder."""
    untouched(block("../outside.txt", "private\n", "public\n"))
    untouched(block("lib/../../made.txt", "", "x\n"))
    untouched(block(f"{os.getcwd()}/outside.txt", "private\n", "public\n"))


def check_needed_no_way_out_through_a_link():
    """Nor does a symbolic link in the folder."""
    project()
    Path("elsewhere").mkdir()
    Path("elsewhere/a.txt").write_text("private\n")
    Path("root/link").symlink_to(Path("elsewhere").resolve(), target_is_directory=True)
    raises(Exception, apply_all, "root", block("link/a.txt", "private\n", "public\n"))
    raises(Exception, apply_all, "root", block("link/new.txt", "", "public\n"))
    assert Path("elsewhere/a.txt").read_text() == "private\n" and not Path("elsewhere/new.txt").exists()


def check_needed_the_git_folder_is_closed():
    """Nothing in the folder .git is changed or made: a hook that is put there runs as a program."""
    untouched(block(".git/config", "[core]\n", "[core]\nhooksPath = x\n"))
    untouched(block(".git/hooks/pre-commit", "", "echo\n"))


def check_needed_a_reply_without_a_block():
    """A reply without any block is an error. Otherwise nobody notices that nothing was changed."""
    untouched("I have changed the limit.\n")
