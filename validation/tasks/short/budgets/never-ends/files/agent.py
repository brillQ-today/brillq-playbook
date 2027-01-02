"""The loop of our agent."""


def run(task, model, tools):
    messages = [{"role": "user", "content": task}]
    while True:
        step = model(messages)
        if "answer" in step:
            return step["answer"]
        messages.append({"role": "assistant", "content": f"{step['tool']} {step['args']}"})
        result = tools[step["tool"]](**step["args"])
        messages.append({"role": "tool", "content": str(result)})
