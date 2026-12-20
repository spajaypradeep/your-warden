# Testing

Tests use temporary directories, synthetic documents, mock counters, and no
external service. The key property is: denied requests have zero protected
adapter executions.

- Sources: `tests/`, `demo.py`, `benchmark_phase75.py`.
- Run: `python -m pytest -q`.
- Common mistake: weaken assertions simply to obtain a green build.
- Debug: run one test with `-vv` and inspect temporary state only.
- Exercise: test an unapproved destination leaves an adapter count at zero.
- Interview: Why is execution-count evidence stronger than a model refusal message?
