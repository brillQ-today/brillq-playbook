from prompt import build

passages = [{"source": "handbook.pdf, p. 12", "text": "Returns are free for 30 days."}, {"source": "faq.html", "text": "We ship to Norway."}]
prompt = build("How long can I return a parcel?", passages, 2000)
print(prompt)
assert '<document id="1" source="handbook.pdf, p. 12">\nReturns are free for 30 days.\n</document>' in prompt
assert prompt.index("We ship to Norway.") < prompt.index("How long can I return a parcel?")
