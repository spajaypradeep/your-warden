# Policy engine

`PolicyEngine` reads strict YAML rules in order. A rule can `ALLOW`, `DENY`, or
`REQUIRE_APPROVAL`; no matching rule means deny.

- Sources: `policy.py`, `validation.py`, `policies/*.yaml`.
- Example: `student-commit-needs-review` matches only a student and workspace.
- Common mistake: treating caller-supplied role JSON as an identity proof.
- Debug: make an invalid YAML rule and confirm `ConfigurationError` occurs.
- Exercise: add a deny rule before an allow rule and predict precedence.
- Interview: Why is default deny important for unknown tools?
