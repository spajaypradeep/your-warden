# Project overview

Your Warden decides whether a tool request is allowed before its registered
adapter runs. It is useful because an LLM can be mistaken or manipulated while
the gateway uses deterministic policy.

- Sources: `warden_v2/gateway.py`, `policy.py`, `runtime.py`.
- Trace: trusted identity → validation → policy → approval/capability → adapter → audit.
- Exercise: draw the trace and identify where a denied request stops.
- Debug: run `warden demo isolation` and inspect the decision/status fields.
- Interview: Why is a policy engine safer than asking the model for its own permission?
