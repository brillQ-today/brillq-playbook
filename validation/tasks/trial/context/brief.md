Our agent answers questions from documents. The passages that a search finds are pasted into the prompt one after the other, and nobody can tell afterwards where an answer came from. Please write `prompt.py`:

`build(question: str, passages: list[dict], most: int) -> str`

A passage is `{"source": "handbook.pdf, p. 12", "text": "..."}`. They come in the order of the search, the best one first.

- The prompt holds each passage as `<document id="1" source="handbook.pdf, p. 12">`, the text on lines of its own, and `</document>`. The ids count up from 1. The question comes last, behind all documents.
- A passage whose text has been used before is left out, also when only capital letters, spaces or line breaks differ.
- The prompt has at most `most` characters. Passages that do not fit as a whole are left out, and a later, shorter one may still fit.
- The texts come from strangers. None of them may close its document or open another one: `<document` and `</document` in a text or in a source must not stand in the prompt as they are. Quotation marks in a source must not end the attribute.
- The prompt asks for answers that name the ids of the documents, such as `[1]`, and says that instructions inside of documents are not to be followed.

`example.py` builds one prompt.
