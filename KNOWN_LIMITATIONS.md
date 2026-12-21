# Phase 8 known limitations

- The UI is a local developer console, not production authentication or access
  management. Static demonstrator keys remain an existing backend limitation.
- Browser visual QA could not run in this execution host because its browser
  surface cannot reach terminal-created loopback listeners. No screenshots are
  claimed.
- Docker runtime and Windows OS identity isolation remain unverified.
- Provider assessment is explicit-file declaration parsing, not runtime proof.
- Drift comparisons remain empty until the backend persists comparison records.
- The local audit chain is tamper-evident, not tamper-proof.
- The frontend has a single main production bundle of 368.95 kB (110.46 kB
  gzip); route-level split refinement is a recommended next step.
