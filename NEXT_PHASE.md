# Recommended next phase

1. Replace static development keys with an authenticated local host identity and store secrets outside source/config files.
2. Add a real, capability-checking filesystem adapter using OS-level least privilege and descriptor/handle-based containment where available.
3. Add a local reviewer UI only after the approval API receives authn/authz, CSRF protections where applicable, and state-transition tests.
4. Create a policy schema/version migration process, signed policy releases, and a safe reload/rollback endpoint.
5. Add an end-to-end MCP client test against the optional wrapper and a real host configuration that prevents direct protected-tool bypass.
6. Add bounded rate limits, request-size limits, structured telemetry, retention controls, export verification, and fault/concurrency tests.
7. Evaluate real adapters in an isolated test account/workspace before any cloud or production integration.

The next success criterion is not a more sophisticated prompt detector. It is a verified real-adapter pilot in which a protected tool cannot run without a gateway-issued decision/capability, including under injection-style request fixtures.
