from jobs import wait_for

clock = [0.0]
answers = iter([{"state": "running"}, {"state": "running"}, {"state": "done", "result": 42}])


def sleep(seconds):
    clock[0] += seconds


result = wait_for("J1", lambda job: next(answers), sleep, lambda: clock[0])
assert result == {"state": "done", "result": 42}, result
assert clock[0] == 3, clock
print("The example works.")
