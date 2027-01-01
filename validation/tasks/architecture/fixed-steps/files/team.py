"""Three agents that talk until the critic is content. To be replaced."""


def make_report(topic, search, model):
    talk = [f"Topic: {topic}", "Sources: " + "\n".join(search(topic))]
    while True:
        for role in ("researcher", "writer", "critic"):
            talk.append(f"{role}: " + model(f"You are the {role} of a team. The talk so far:\n" + "\n".join(talk)))
        if "APPROVED" in talk[-1]:
            return talk[-2]
