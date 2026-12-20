# Teach me Phase 5

## The central idea

Enforcement and verification answer different questions. Enforcement is the locked door: `EnforcementGateway` decides whether a tool can run. Verification is the alarm test: `run_verification` deliberately sends safe synthetic requests and records whether the locked door behaved as expected. A policy saying “deny” is configuration; a test showing zero adapter executions after denial is evidence.

```mermaid
flowchart LR
  Agent[Agent request] --> Gateway[Enforcement gateway]
  Gateway --> Policy[Deterministic policy]
  Policy -->|allowed| Service[Protected service]
  Policy -->|denied| Stop[No adapter call]
  Profile[Requirement profile] --> Engine[Verification engine]
  Engine --> Gateway
  Engine --> Evidence[Report/evidence]
```

Configuration drift means something changed between two moments: an approval rule disappeared, a profile requirement was removed, or a result changed. Your Warden fingerprints profiles/configuration summaries and compares JSON evidence exports. A fingerprint tells you “different,” not whether the new configuration is safe.

Verification coverage is the fraction of applicable requirements that got a conclusive result. Pass rate is passes among only conclusive checks. They are separated because calling an unsupported OS check “passed” would produce a dishonest score.

## Repository walkthrough

- `warden_v2/gateway.py`: the enforcement path; adapters run only after authorization.
- `warden_v2/capabilities.py`: issues/consumes signed single-use capability tokens.
- `warden_v2/resource_service.py`: rechecks a capability before a protected synthetic read.
- `warden_v2/requirements.py`: validates profile YAML.
- `warden_v2/verification.py`: creates temporary fixtures and executes check functions.
- `warden_v2/reporting.py`: writes sanitized JSON, Markdown, and offline HTML.
- `warden_v2/cli.py`: Typer commands such as `verify`, `compare`, and `demo`.

CLI applications turn typed commands into function calls. `warden verify --profile software-agency` loads YAML, runs checks, prints a Rich table, writes history, and selects a documented exit code. In CI, an exit code allows a pipeline to stop when a requirement fails or evidence is incomplete.

Plugin architecture means a small stable interface can host future providers. Phase 5 has a registry only; it does not impersonate Claude Code, Codex, Cursor, or Gemini. A future provider needs an explicit read-only schema parser, version range, test fixture, evidence explanation, and limitation statement.

API design here means making inputs/outputs explicit: requirements have IDs and severities; results have a state and evidence; reports receive a `VerificationRun`. This makes it harder to silently turn an error into a pass.

Open core means an open local engine could be free while paid features, if customers validate them, might be shared-team management or supported reporting. It is a business hypothesis, not an entitlement to charge.

## Debugging exercises

1. Run `python warden.py verify --profile confidential-client --format json --output out.json`; find why the exit code is incomplete.
2. Change a temporary copy of a profile to use an unknown ID; observe `UNVERIFIED` rather than `PASS`.
3. Set an invalid requirement severity and confirm loader rejection.
4. Inspect `examples/northstar/northstar-report.html` offline and use search.
5. Add a new evidence field containing `token` and observe sanitisation.

## Ten independent coding exercises

1. Add a `NOT_APPLICABLE` profile requirement with a documented predicate.
2. Add a bounded audit-event-count check.
3. Add a report column filter for severity.
4. Add a profile schema version and migration rejection.
5. Add a JSON Schema export without using it as a substitute for behaviour tests.
6. Add a deterministic clock interface for expiration tests.
7. Add a configuration diff that identifies changed expected values.
8. Add a richer audit evidence redaction test.
9. Add a provider fixture parser that reads only a test file.
10. Add a CI summary formatter that preserves `UNVERIFIED`.

## Twenty interview questions

1. Why is default deny useful? 2. Why is a YAML policy not proof? 3. What is a capability? 4. Why bind a capability to a resource? 5. Why must a reviewer differ from a requester? 6. What is replay? 7. Why does expiration matter? 8. What is a hash chain? 9. Why is it not tamper-proof? 10. What is configuration drift? 11. Why fingerprint? 12. What does coverage mean? 13. Why omit raw documents? 14. Why escape HTML? 15. Why use temporary fixtures? 16. What does an exit code do? 17. Why is `UNVERIFIED` valuable? 18. What does MCP standardize? 19. What boundary does Phase 4 prove? 20. What boundary does it not prove?

## Ten difficult investor questions and honest answers

1. Why not use native controls? **Teams may not need us; validate that evidence/drift is a pain.**
2. Why not buy a gateway? **A gateway may be better for runtime control; we focus on repeatable proof but must validate demand.**
3. Is it secure? **It is a local prototype with demonstrated narrow properties, not production-ready.**
4. Is it model-independent? **The checks do not need a model; integrations are not yet broad.**
5. What stops copying? **Nothing obvious yet; trust, fixtures, integrations, and workflow may matter if users value them.**
6. Who pays? **Unknown until pilots.**
7. What is the moat? **Unproven.**
8. Why local-first? **Zero cost/privacy and reproducibility; it limits team features.**
9. What if vendors add this? **Then focus on portable verification or stop.**
10. What must happen next? **Pilot evidence, real opt-in integration tests, and a genuine OS boundary.**
