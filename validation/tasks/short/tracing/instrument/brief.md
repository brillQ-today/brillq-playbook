`agent.py` answers questions of our customers with a model and two tools. When a run is slow, expensive or wrong, we cannot see why. Please add tracing with OpenTelemetry, by its semantic conventions for generative AI, so that we can look into every run. The packages `opentelemetry-api` and `opentelemetry-sdk` are installed.

`agent.py` only takes a tracer from `opentelemetry.trace`. The program that uses it sets up where the spans go. What `agent.py` answers stays the same.

`example.py` prints the spans of one run.
