class Clock:
    def __init__(self):
        self.time, self.pauses = 1000.0, []

    def sleep(self, seconds):
        assert seconds > 0, seconds
        assert len(self.pauses) < 200, "it does not end"
        self.pauses.append(seconds)
        self.time += seconds

    def now(self):
        return self.time


def wait(answer, **more):
    from jobs import wait_for
    clock, asked = Clock(), []

    def status(job):
        asked.append(clock.time - 1000)
        return answer(len(asked), clock.time - 1000)

    return wait_for("J1", status, clock.sleep, clock.now, **more), clock, asked


def fails(number, time):
    raise ConnectionError(f"no answer {number}")


def check_the_pauses_grow():
    """The pauses are 1, 2, 4, 8, 16 and 30 seconds, and 30 after that."""
    result, clock, _ = wait(lambda number, time: {"state": "done", "result": "x"} if time > 110 else {"state": "running"})
    assert clock.pauses == [1, 2, 4, 8, 16, 30, 30, 30] and result == {"state": "done", "result": "x"}, clock.pauses


def check_a_finished_job_needs_no_pause():
    """A job that is done at once is returned without a pause, and a failed one as well."""
    for answer in ({"state": "done", "result": None}, {"state": "failed", "error": "disk full"}):
        result, clock, _ = wait(lambda number, time, answer=answer: answer)
        assert result == answer and clock.pauses == []


def check_it_never_takes_longer():
    """It ends after exactly the longest time, and asks once more at the end."""
    result, clock, asked = wait(lambda number, time: {"state": "running"}, most=100)
    assert sum(clock.pauses) == 100 and asked[-1] == 100, (clock.pauses, asked)
    assert result["state"] == "running" and abs(result["waited"] - 100) < 1e-6, result


def check_an_error_is_not_the_end():
    """One or two errors in a row are overlooked."""
    result, _, _ = wait(lambda number, time: fails(number, time) if number in (1, 2, 4) else {"state": "done", "result": 1} if number > 4 else {"state": "running"})
    assert result == {"state": "done", "result": 1}, result


def check_three_errors_in_a_row():
    """Three errors in a row end it, with the text of the last one."""
    result, _, asked = wait(fails)
    assert result == {"state": "unknown", "error": "no answer 3"} and len(asked) == 3, result
