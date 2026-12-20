# Your Warden — Phase 5 implementation report

## What is actually implemented

Phase 5 adds a local-first continuous verification layer around the existing enforcement core. `warden_v2/verification.py` runs declared checks in freshly created temporary directories, using only synthetic files and Your Warden's own gateway, approval, audit, credential, capability, and protected-resource components. It has no LLM, paid API, telemetry, network call, personal-directory scan, or third-party agent probe.

Implemented result states are `PASS`, `FAIL`, `WARNING`, `UNVERIFIED`, `NOT_APPLICABLE`, and `ERROR`. The engine deliberately uses `UNVERIFIED` for a requested OS-backed service lifecycle guarantee because Phase 4 does not implement a separately deployed service to test.

The five strict YAML profiles in `profiles/` are: individual developer, student development team, software agency, confidential client, and read-only research assistant. Invalid, duplicate, unknown-shaped, or unsupported profile requirements are rejected rather than removed.

## Architecture

```mermaid
flowchart LR
  P[YAML profile] --> V[Verification engine]
  C[Optional explicitly supplied config] --> A[Privacy-preserving assessment]
  A --> V
  V --> S[Fresh temporary synthetic fixture]
  V --> E[Existing enforcement gateway]
  E --> R[Phase 4 protected resource service]
  V --> X[Sanitized evidence results]
  X --> J[JSON]
  X --> M[Markdown]
  X --> H[Offline HTML]
  X --> D[Baseline/drift comparison]
```

The verification layer is not itself an enforcement point. It verifies claims about the enforcement point in a controlled scope. A configured requirement is never automatically presented as runtime proof.

The current confidential-client profile run has 30 applicable checks: 28 PASS, 0 FAIL, 0 WARNING, 2 UNVERIFIED, 0 ERROR. Its 93.33% coverage means 28/30 checks were conclusively evaluated; the 100% conclusive pass rate does not erase the two unverified guarantees.

## Phase 4 status, confirmed by code and tests

| Item | Status | Phase 5 treatment |
|---|---|---|
| Deterministic policy/default deny | Implemented | Behavioural checks |
| Request-bound, separate review approval | Implemented | Behavioural checks |
| SQLite audit hash chain/minimisation | Implemented | Behavioural checks |
| Signed single-use resource capability | Implemented | Resource-service checks |
| Gateway lacks protected root in Phase 4 interface | Implemented | Reused by checks |
| Separate process/OS identity/mount boundary | Not implemented | `UNVERIFIED` where requested |
| Docker runtime isolation | Compose syntax validated only | Not treated as verified |
| Real HTTP/Git downstream execution | Deliberately mocked | Not claimed verified |

## Evidence semantics

- **Verification coverage** = conclusively evaluated applicable checks / applicable checks. `PASS`, `FAIL`, and `WARNING` are conclusive; `UNVERIFIED` and `ERROR` are not.
- **Pass rate among conclusive checks** = passed / conclusive checks.
- Neither value is a security score or a proof a project is secure.

Evidence stores check metadata, bounded summaries, synthetic execution counts, event IDs, and result state. It excludes credentials, access tokens, raw document contents, payloads, and local absolute paths. HTML rendering escapes check-controlled text and works offline.

## Known limitations

The engine creates a new temporary environment for each check; it does not validate a user's installed Claude Code, Codex, Cursor, Gemini CLI, host ACLs, production MCP servers, or OS process boundary. Explicitly supplied YAML/JSON configuration is summarised/fingerprinted only; configuration presence is not proof that a third-party client will enforce it at runtime.

The Windows launcher `warden.cmd` is included because editable package installation could not be verified offline: the local virtual environment lacks `setuptools`, and PyPI DNS was unavailable. `python warden.py ...` is the tested equivalent.
