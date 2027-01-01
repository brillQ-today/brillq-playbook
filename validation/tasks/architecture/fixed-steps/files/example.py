from report import make_report

SOURCES = ["Sales of heat pumps rose by 12% in 2026.", "Two makers hold 61% of the market."]
DRAFT = " ".join(["Sales of heat pumps rose by 12% in 2026 and two makers hold 61% of the market."] * 5)
prompts = []


def model(prompt):
    prompts.append(prompt)
    return DRAFT if len(prompts) == 1 else "OK"


result = make_report("heat pumps", lambda topic: SOURCES, model)
assert result == {"status": "ok", "report": DRAFT}, result
assert len(prompts) == 2, f"{len(prompts)} calls of the model"
print("The example works.")
