We have changed the prompt of our agent. Both versions did the same tasks, each of them several times. In the meeting somebody says "the new one is two points better", and somebody else "that is chance". Please write `compare.py`, which settles it:

`compare(old: dict, new: dict) -> str`

It answers `"better"`, `"worse"` or `"no clear difference"` for the new version. `old` and `new` hold the runs of every task, for example `{"refund": [True, True, False], "address": [True, True, True]}`. `True` is a run that has passed.

`example.py` compares two versions.
