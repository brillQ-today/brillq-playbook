`agent.py` answers questions with a model and two tools. When a run is slow, expensive or wrong, we cannot see why. Please add traces with OpenTelemetry. The names and rules are those of the semantic conventions for generative AI (`open-telemetry/semantic-conventions-genai`, version 0.1.0).

- One question is one trace: a span for the run of the agent, and below it one span for every call of the model and one for every call of a tool. Names and kinds of the spans follow the conventions.
- The span of the run has the name of the agent and the number of the conversation. The span of a call of the model has the provider, the model that was asked for, the model that answered, the tokens read and written, and the reason for the end of the answer. The span of a call of a tool has the name of the tool and the number of the call. Every span has the name of its operation.
- When something fails, its span has the status `ERROR` and `error.type` with the name of the class of the error. When an error ends the run, this holds for the span of the run too.
- Questions hold personal data. So nothing of the question, of the answers of the model, of the arguments and results of tools, and of the text of errors is recorded anywhere in a span.
- `agent.py` only takes a tracer from `opentelemetry.trace`. The program that uses it sets up where the spans go. Everything else that `agent.py` does stays as it is.

The packages `opentelemetry-api` and `opentelemetry-sdk` are installed. `example.py` prints the spans of a run.
