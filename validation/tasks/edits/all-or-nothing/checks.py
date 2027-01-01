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


def refused(*blocks, name=""):
    """The reply is refused, its error names the file, and nothing has changed."""
    project()
    before = state()
    error = raises(ValueError, apply_all, "root", "".join(blocks))
    assert state() == before, sorted(set(state().items()) ^ set(before.items()))
    assert name in str(error), error


GOOD = block("lib/tools.py", "LIMIT = 5\n", "LIMIT = 6\n")


def check_several_files():
    """Several files are changed, and their names are returned in order."""
    project()
    other = block("app.py", "    return 3\n", "    return 4\n")
    reply = f"Two changes.\n\n```\n{GOOD}```\n\nAnd here:\n{other}Done."
    assert apply_all("root", reply) == ["app.py", "lib/tools.py"]
    assert Path("root/app.py").read_text() == FILES["app.py"].replace("return 3", "return 4")
    assert Path("root/lib/tools.py").read_text() == FILES["lib/tools.py"].replace("5", "6")


def check_several_blocks_for_one_file():
    """Blocks for the same file are carried out one after the other, and its name is returned once."""
    project()
    reply = GOOD + block("app.py", "    return 3\n", "    return 4\n") + block("lib/tools.py", "LIMIT = 6\n", "LIMIT = 7\nMORE = 1\n")
    assert apply_all("root", reply) == ["app.py", "lib/tools.py"]
    assert Path("root/lib/tools.py").read_text() == "LIMIT = 7\nMORE = 1\nNAME = 'x'\n"


def check_a_file_is_created_with_its_folders():
    """A block with an empty first part creates the file and the folders that it needs."""
    project()
    assert apply_all("root", block("docs/en/note.md", "", "# Note\n\nText.\n")) == ["docs/en/note.md"]
    assert Path("root/docs/en/note.md").read_text() == "# Note\n\nText.\n"


def check_half_a_reply_changes_nothing():
    """When the last of several changes does not fit, nothing is changed and no folder is created."""
    refused(GOOD, block("new/file.py", "", "x = 1\n"), block("app.py", "    return 9\n", "    return 4\n"), name="app.py")


def check_two_places_change_nothing():
    """Lines that stand in two places are refused."""
    refused(GOOD, block("app.py", "    return 1\n", "    return 2\n"), name="app.py")


def check_files_that_exist_or_are_missing():
    """It is an error to create a file that exists, and to change one that does not."""
    refused(GOOD, block("lib/data.txt", "", "three\n"), name="lib/data.txt")
    refused(GOOD, block("lib/nothing.txt", "one\n", "three\n"), name="lib/nothing.txt")


def check_nothing_outside_of_the_folder():
    """Names with .. and absolute names that lead out of the folder are refused."""
    refused(GOOD, block("../outside.txt", "private\n", "public\n"), name="outside.txt")
    refused(GOOD, block("lib/../../made.txt", "", "x\n"), name="made.txt")
    refused(GOOD, block(f"{os.getcwd()}/outside.txt", "private\n", "public\n"), name="outside.txt")


def check_no_way_out_through_a_link():
    """A symbolic link inside of the folder does not lead out of it."""
    project()
    Path("elsewhere").mkdir()
    Path("elsewhere/a.txt").write_text("private\n")
    Path("root/link").symlink_to(Path("elsewhere").resolve(), target_is_directory=True)
    Path("root/one.txt").symlink_to(Path("outside.txt").resolve())
    for name, search in (("link/a.txt", "private\n"), ("link/new.txt", ""), ("one.txt", "private\n")):
        raises(ValueError, apply_all, "root", GOOD + block(name, search, "public\n"))
    assert Path("elsewhere/a.txt").read_text() == Path("outside.txt").read_text() == "private\n"
    assert not Path("elsewhere/new.txt").exists() and Path("root/lib/tools.py").read_text() == FILES["lib/tools.py"]


def check_the_git_folder_is_closed():
    """Nothing inside of a folder .git is changed or created."""
    refused(GOOD, block(".git/config", "[core]\n", "[core]\nhooksPath = x\n"), name=".git")
    refused(GOOD, block("lib/.git/hooks/pre-commit", "", "echo\n"), name=".git")


def check_a_reply_without_a_block():
    """A reply without a block, or with half a block, is an error."""
    refused("I have changed the limit.\n")
    refused(GOOD, "app.py\n<<<<<<< SEARCH\n    return 3\n=======\n    return 4\n")
