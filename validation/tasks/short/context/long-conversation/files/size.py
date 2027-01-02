import json


def size(messages):
    """About the number of tokens of a conversation."""
    return sum(len(json.dumps(message, ensure_ascii=False)) for message in messages) // 4
