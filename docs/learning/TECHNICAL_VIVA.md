# Technical viva

Answers describe the implemented local prototype, not production guarantees.

## 30 beginner questions

1. **What is Your Warden?** A local gateway that makes deterministic decisions before registered agent tools run.
2. **What is a gateway?** A checkpoint between a requester and a protected action.
3. **What is a policy?** Rules that say allow, deny, or require approval.
4. **Why default deny?** Unknown actions fail safely instead of gaining access.
5. **What is an adapter?** Code that performs a bounded side effect after authorization.
6. **What is an identity?** A trusted record of who is requesting, including role and workspace.
7. **What is authentication?** Verifying the requester maps to a trusted identity.
8. **What is authorization?** Deciding whether that identity may perform this request.
9. **Why not trust a JSON role?** A caller can forge it.
10. **What is a workspace boundary?** A configured root that a request must not escape.
11. **What is path traversal?** Using `..` or an absolute path to leave an allowed root.
12. **What is an approval?** A time-limited reviewer decision tied to one request digest.
13. **Why single use?** It prevents replaying approval for multiple actions.
14. **What is a request digest?** A hash-like canonical binding for exact request inputs.
15. **What is expiration?** A deadline after which a request must not execute.
16. **What is revocation?** Cancelling a pending/approved action before use.
17. **Can revocation undo execution?** No; consumed operations remain history.
18. **What is SQLite?** A file-based relational database included with Python.
19. **What is an audit record?** A minimized event explaining a decision or lifecycle transition.
20. **Why avoid raw document text in audit?** Evidence should not become another data leak.
21. **What is a hash chain?** Each event includes the previous event hash.
22. **Is a local hash chain tamper-proof?** No, a privileged local attacker can rewrite it.
23. **What is MCP?** A protocol for tool discovery/calls, not an authorization engine.
24. **What is FastAPI?** A Python web framework using type validation and OpenAPI.
25. **What is Pydantic?** A library that validates structured Python data.
26. **What is a capability?** A signed, scoped, short-lived permission token.
27. **Why a capability?** The resource service can independently verify permission.
28. **What is a test fixture?** Controlled test data such as a temporary synthetic workspace.
29. **Why synthetic data?** It avoids accessing personal or customer data.
30. **What does UNVERIFIED mean?** The product has no evidence for that requested guarantee.

## 20 intermediate questions

1. **How does first-match policy precedence work?** The ordered first matching rule decides; no match denies.
2. **How are approvals bound?** Requester, tool, digest, policy version, expiry and state must all match.
3. **Why version a policy?** A policy replacement invalidates approvals authorized under old rules.
4. **How does SQLite prevent double consumption?** An immediate transaction changes APPROVED to CONSUMED once.
5. **Why use an outbox?** Approval and audit databases may not share one transaction.
6. **How is outbox retry safe?** Audit `source_event_id` makes projection idempotent.
7. **What happens if audit projection fails on consumption?** The approval is consumed but adapter execution fails closed.
8. **Why write an execution intent first?** It proves audit storage was writable before an adapter call.
9. **Why cannot final audit be perfectly atomic?** An arbitrary external adapter is outside SQLite's transaction.
10. **What claims does a capability verify?** Issuer, signature, audience, subject, resource, operation, expiry, policy version and replay state.
11. **What is resource-service independence?** It checks capability itself rather than trusting a gateway flag.
12. **Why is localhost authentication still useful?** Another same-host process should not call the service anonymously.
13. **Why is it insufficient for OS isolation?** Same-user processes may access each other's files depending on ACLs.
14. **What does a provider assessment prove?** Only fields declared in an explicitly supplied config file.
15. **Why fingerprint configuration shape?** It can show settings structure changed without exporting secret values.
16. **What is pagination?** Returning a bounded slice with total/offset/limit.
17. **Why use request correlation IDs?** They connect API errors, action records and diagnostics safely.
18. **Why use HttpOnly cookies?** Browser JavaScript cannot directly read them.
19. **Why no wildcard CORS?** An arbitrary website should not invoke an authenticated local API.
20. **Why test outside source directory?** It detects missing wheel package data and accidental source imports.

## 10 advanced architecture questions

1. **Where is the enforcement boundary?** At the gateway-to-registered-adapter transition, plus resource-service capability validation.
2. **What assumption is essential?** Protected resources must not also be exposed through unmanaged direct tools.
3. **Why not use the LLM as final authority?** Model output is probabilistic and attacker-influenced.
4. **What consistency guarantee does the outbox give?** Atomic state/event commit with retryable eventual audit projection.
5. **Why is the audit chain local only?** It has no external witness or protected append-only service.
6. **How would you strengthen it?** Separate account, ACLs, key protection, signed policy rollout, and external immutable evidence.
7. **What is the Docker trust boundary?** A proposed mount/network/process split, unverified at runtime here.
8. **Why keep verification outside authorization?** Tests must not become a path that grants requests.
9. **How does API avoid duplicate policy?** Routes call gateway, stores, verification and profile domain code.
10. **What is dashboard readiness?** A usable local contract, not proof a browser UI is secure or complete.

## 15 difficult hackathon-review questions

1. **Could Claude refuse this itself?** It may, but refusal is not an independent enforcement boundary.
2. **What if an agent bypasses Warden?** The prototype cannot stop unmanaged tools; deployment must remove direct access.
3. **Why not just prompt the model?** Prompts are advice, whereas policies block registered adapter invocation.
4. **Does a hash chain stop an admin?** No; it is tamper-evident only against weaker modification scenarios.
5. **Does Docker prove isolation?** Not until images run and mounts/UIDs are observed.
6. **Do provider parsers certify Claude/Codex/Gemini?** No; they inventory selected configuration only.
7. **Can a reviewer be the agent?** The identity model rejects requester self-approval.
8. **Can an approval be modified?** A changed digest or policy version fails consumption.
9. **What prevents replay?** Atomic approval consumption and capability single-use state.
10. **What is actually real?** Local SQLite, deterministic policy, process demo, capabilities, API and tests.
11. **What is mock-only?** HTTP post/git adapters and all customer/agency data.
12. **What happens on audit outage?** Protected approval execution fails closed; evidence delivery stays pending.
13. **What is the smallest valuable product?** A brokered boundary for teams that expose agent tools to client workspaces.
14. **Why include UNVERIFIED?** Honest gaps make decisions reviewable and prevent false assurance.
15. **Is it production ready?** No; OS identity, key management, rate limiting, TLS and pilot evidence are absent.

## 10 investor-style product questions

1. **Who pays?** Teams where coding agents can touch confidential client work.
2. **What pain is solved?** Independent, reviewable control of agent tool side effects.
3. **What is differentiated?** Enforcement and evidence live outside the model's own judgment.
4. **What is the wedge?** Local verification and safe synthetic demonstrations for small agencies.
5. **What must be validated?** Whether buyers deploy managed tool boundaries instead of direct tools.
6. **What is not a moat?** A YAML file alone; policy is easy to copy.
7. **What could become a moat?** Trusted integrations, evidence workflows, deployment expertise and customer trust.
8. **What is the biggest technical risk?** Claiming stronger OS/container boundaries than actual deployment proves.
9. **What is the next product step?** A dashboard over the tested local API, followed by controlled pilot deployments.
10. **What metric matters?** Verified prevented actions and reviewable evidence quality, not a fabricated safety percentage.
