from rewrite import problems

OLD = '''# Totals are in EUR ... always.
import os


class Cart:
    def add(self, item):
        self.items.append(item)

    def total(self):
        return sum(self.items)


class Box:
    def total(self):
        return 0


async def send(cart):
    return os.getpid()
'''


def check_a_clean_rewrite():
    """A version that only changes the code inside of a function has no problem."""
    assert problems(OLD, OLD.replace("return 0", "return 1  # nothing in it")) == []


def check_placeholders():
    """Each placeholder is found with the number of its line."""
    for comment in ("# ... rest of the class unchanged ...", "# existing code", "# ... (other methods)", "# Rest of the methods stays"):
        found = problems(OLD, OLD.replace("        return 0\n", f"        return 0\n    {comment}\n"))
        assert len(found) == 1 and "line 16" in found[0], (comment, found)


def check_lost_methods_are_named_with_their_class():
    """A lost method is named with its class, also when another class has one of the same name."""
    found = problems(OLD, OLD.replace("class Box:\n    def total(self):\n        return 0\n", "class Box:\n    pass\n"))
    assert len(found) == 1 and "Box.total" in found[0], found


def check_lost_functions_and_classes():
    """Lost functions are found, async ones too, and those that may go are not."""
    new = OLD[:OLD.index("async def")]
    assert len(problems(OLD, new)) == 1 and "send" in problems(OLD, new)[0]
    assert problems(OLD, new, allowed=("send",)) == []


def check_twins_and_broken_code():
    """A function that stands twice is a problem, and code that is no Python is the only one."""
    found = problems(OLD, OLD + "\n\nasync def send(cart):\n    return 1\n")
    assert len(found) == 1 and "send" in found[0], found
    assert len(problems(OLD, "def broken(:\n    pass\n# ... rest of it\n")) == 1
