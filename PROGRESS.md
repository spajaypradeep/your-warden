# Progress

## Milestone 1 — project initialized

- Date: 2026-12-20
- V1 audit documents re-read.
- Python discovery: Python 3.12 unavailable; Python 3.13 exists at `C:\\Users\\AJAY PRADEEP\\AppData\\Local\\Programs\\Python\\Python313\\python.exe`; launcher defaults to 3.14.
- Decision: build the enforcement core with the Python standard library, with FastAPI/Pydantic/PyYAML as optional interface/configuration dependencies.
- Next: implement policy, identity, workspace validation, approval, audit, adapters, and gateway; then create isolated venv and run tests.

## Milestone 2 — enforcement core and tests

- Implemented the central gateway, strict ordered YAML policies, trusted key-to-identity lookup, canonical request validation, workspace containment, mock-only adapters, SQLite approvals, and hash-chained audit events.
- Created isolated Python 3.13 environment and installed API/MCP/test dependencies successfully.
- Initial test suite result: 16 passed in 1.82 seconds.
- Found during demo: temporary state directory was incorrectly used as the policy directory. Fixed by resolving policies relative to the project package while keeping fixture/SQLite state temporary.
- Next: re-run tests/demo/API smoke check, document results and limitations.

## Milestone 3 — Windows demo resource fix

- API smoke checks succeeded: `/health` 200; unauthenticated tool call 403; trusted tool call 200; separate administrative policy endpoint 200 with reviewer key.
- Optional FastMCP wrapper constructed successfully.
- A demo cleanup failure exposed unclosed SQLite handles on Windows. Reworked audit/approval stores to close every connection explicitly.
- The remaining handle was then traced to the demo's direct test-only SQLite mutation; corrected it to close explicitly too.
- Next: repeat complete verification and write final documentation/test report.

## Milestone 4 — delivery documentation

- Added README, architecture/security model, test report, limitations, Windows setup, beginner guide, and next-phase documents.
- The source project remains separate from the V1 clone. No V1 files were modified.
- Final verification status: Python compile check passed; 16 pytest tests passed in 1.53 seconds; seven-scenario synthetic demo completed; FastAPI approval workflow and FastMCP construction smoke checks passed.
- Remaining work is intentionally documented in `LIMITATIONS.md` and `NEXT_PHASE.md`; production readiness is not claimed.

## Milestone 5 — Phase 3 real filesystem and local identity

- Read the existing source, progress, limitation, and architecture documents before changes.
- Added a read-only `RealFilesystemAdapter` limited to an explicit synthetic workspace, allowed text types, and 4 KiB maximum files. It rechecks containment, rejects observed links/reparse points, and validates the opened descriptor as a regular file.
- Added generated digest-only local credentials with expiry, revocation, and separate requester/reviewer identities. Added `.env.example` placeholders; no generated secret is committed or printed.
- Added a real official-SDK MCP stdio server and independent client. The first integration attempt exposed an invalid bare-dict structured response; it was corrected to a Pydantic MCP response model before successful protocol validation.

## Milestone 6 — Phase 3 validation and measurement

- Added Phase 3 tests for real files, empty/missing/unsupported/oversized files, workspace escapes, credentials, approval concurrency, sensitive audit minimization, policy errors, and MCP communication.
- Final test result: 28 passed, 1 skipped in 12.29 seconds. The skip is Windows symlink creation unsupported in this environment.
- Ran the local benchmark and recorded its actual results in `BENCHMARK_RESULTS.md`.
- Added Phase 3 security boundary, adapter, identity, MCP, report, and teaching documents. Production readiness is not claimed.

## Milestone 7 — final path hardening and verification

- Identified that resolving before inspecting a path can hide an in-workspace symbolic link. Validation now rejects observed link/reparse components before canonical resolution; adapter configuration preserves the original workspace root for its recheck.
- Re-ran compilation, full tests, official MCP lifecycle demo, real filesystem demo, and benchmark after the hardening change.
- Final evidence: 28 passed, 1 skipped in 12.29 seconds; MCP discovered exactly one intentionally exposed tool and received an `ALLOW`/`EXECUTED` structured result; synthetic filesystem demo preserved successful-read count at two after all denials.

## Milestone 8 — Phase 4 capability boundary

- Re-read implementation, Phase 3 report, boundary, benchmark, and progress records before Phase 4 changes.
- Implemented Ed25519 JWT capabilities through PyJWT/cryptography with scope, expiry, audience, policy-version, revocation, and single-use verification at the protected resource service.
- Added Phase 4 runtime where the gateway/requesting identity receives only a protected workspace label while the resource service owns the synthetic root.
- Added actual Phase 4 stdio MCP server/client, reviewer demonstration, benchmark, regression tests, identity/deployment guidance, Docker isolation scaffold, security guarantee review, and handover.

## Milestone 9 — Phase 4 verification

- Final complete suite result: 42 passed, 1 skipped in 15.45 seconds. The symbolic-link skip remains environment-dependent and is preserved.
- Phase 4 MCP discovery exposed one tool and returned `ALLOW`/`EXECUTED`; reviewer demo showed independent expiration/revocation/forgery rejection with no extra protected reads.
- Docker 29.8.1 was available and Compose syntax/security configuration validation passed; container build/run validation remains pending. No production-readiness claim is made.

## Milestone 10 — Phase 5 continuous verification

- Read the Phase 5 specification, existing Phase 3/4 reports, security boundary/guarantees, capability/resource model, limitations, and performance record. Baseline before changes: 42 passed, 1 skipped in 30.74 seconds.
- Created a nested, isolated Git repository because the enclosing home-level worktree contained unrelated user data. Committed checkpoint `5b9084d` on `codex/phase5-verification`; no parent worktree changes were staged.
- Implemented strict YAML profiles, synthetic verification checks, privacy-preserving explicit configuration assessment, configuration fingerprinting, baseline comparison, local JSON/Markdown/HTML reports, an integration registry, CLI, Windows launcher, Northstar demo, CI example, and Phase 5 strategy/learning material.
- An initial editable install could not fetch build tooling because PyPI DNS was unavailable; no system installation was attempted. The direct Python/Windows launcher is tested and documented.

## Milestone 11 — Phase 5 final validation

- Phase 5-specific tests: 7 passed in 15.76 seconds.
- Full suite: **49 passed, 1 skipped in 42.99 seconds**. The symlink skip remains visible and environment-dependent.
- Generated a software-agency HTML report with baseline comparison, an explicit synthetic-config Markdown report, and the Northstar evidence bundle. The demo's FAIL/WARNING/UNVERIFIED states are deliberately synthetic and labelled as such.
- Remaining scope: OS-backed separate service lifecycle, third-party runtime verification, actual client configuration adapters, package distribution with available build tooling, real pilot validation, and all production-hardening work.

## Milestone 12 — Phase 6 usability and reliability

- Baseline on new `codex/phase6-usability` branch: 49 passed, 1 skipped in 43.57 seconds.
- Added a pure-Python PEP 517 backend because setuptools/PyPI were unavailable in the development venv; dependency-free local installation and installed console/module execution were validated outside the Codex temp-cache sandbox.
- Added read-only doctor, explicit-file provider parsers/fixtures, schema versioned approval storage, atomic revocation, revocation events, API revoke endpoint, and Phase 6 docs.

## Milestone 13 — Phase 6 verification

- Full suite: 54 passed, 1 skipped in 64.63 seconds. Phase 6 focused tests cover revocation lifecycle/concurrency/schema events, provider parsing/redaction, unsupported extension handling, CLI doctor/help/assessment, and verification-engine revocation evidence.

## Milestone 14 — Phase 7 process resource boundary

- Baseline: 54 passed, 1 skipped in 23.78 seconds; branch `codex/phase7-isolation` created.
- Added a temporary, localhost-only synthetic resource child process with independent capability validation, per-demo service credential, readiness, controlled shutdown, and fail-closed unavailability behavior.
- Focused lifecycle test passed. OS service identity, Docker runtime isolation, and hash-chain mirroring of approval lifecycle events remain explicitly unverified/pending.

## Milestone 15 — Phase 7.5 backend completion

- Baseline from `1ca8c1b`: 55 passed, 1 skipped in 37.11s. Branch: `codex/phase7-5-backend-completion`.
- Added approval schema v3/audit schema v2, transactional lifecycle outbox,
  idempotent audit projection, pre-execution intent evidence, migration and
  audit-outage fail-closed tests.
- Added local `/api/v1` dashboard backend with local viewer/reviewer sessions,
  pagination, request IDs, OpenAPI export, verification/report persistence and
  no arbitrary host-path execution route.
- Added synthetic service controls, guided `warden init`, expanded CLI, offline
  report context sections, Compose demonstration, wheel data fixes, benchmark,
  dashboard contracts and founder learning material.

## Milestone 16 — Phase 7.5 validation

- Full suite: **63 passed, 1 skipped, 1 dependency deprecation warning in
  87.43s**. The preserved skip is Windows symbolic-link permission.
- Compose static configuration passed; Docker runtime is blocked by Desktop named
  pipe permissions. Clean dependency installation is blocked by PyPI DNS.
- Wheel 0.7.0 built successfully after correcting a stale backend metadata
  version; installed console/module/native verification succeeded outside the
  source checkout with existing dependencies. `warden demo full` completed with
  intentional exit code 1 because it visibly includes a synthetic FAIL.

## Milestone 17 — Phase 7.5 final package and regression evidence

- Regenerated `docs/dashboard/openapi.json` from the live FastAPI application
  and compiled the enforcement package/tests.
- Final regression: **63 passed, 1 skipped, 1 dependency deprecation warning in
  86.52s**. The preserved skip is Windows symbolic-link permission.
- Built the exact current 0.7.0 wheel with the offline project backend; verified
  bundled policy/profile/provider assets and reinstalled it with `--no-deps`.
  Outside the source checkout, version, doctor, profile listing, and verification
  commands succeeded.
- The rebuilt package's `demo full` created agency, provider, isolation, audit,
  and offline HTML evidence. It returned 1 only for the intentional synthetic
  failed control. Docker daemon and PyPI DNS were not retried because their
  environment blockers did not change.

## Milestone 18 — Phase 8 connected dashboard

- Preserved the Phase 8 recovery checkpoint and built a strict TypeScript React
  dashboard against the existing `/api/v1` backend. The session discovery route
  reports a cookie's trusted role without creating or elevating a session.
- Implemented every planned dashboard route with typed API methods, real
  reviewer/viewer gating, loading/error/empty states, evidence detail, explicit
  config assessment, reports, isolation, diagnostics, settings, and a lazy
  evidence chart. The UI retains no bootstrap credential.
- Updated Vitest and Zod to resolve the approved `npm audit` findings; post-update
  audit reported zero vulnerabilities. No optional packages were added.

## Milestone 19 — Phase 8 validation and handover

- Frontend unit/component suite: 3 files, 7 passed. Strict TypeScript passed.
  Production build passed with a 370.63 kB initial JS bundle and code-split
  chart chunk. Focused backend API regression: 8 passed, 1 existing warning;
  final full regression: 63 passed, 1 skipped, 1 warning in 161.94s.
- Added the conservative `start-warden.ps1` launcher, implementation/security/
  API/user setup documentation, final report, and first-year frontend guide.
- Live browser screenshot work is blocked by loopback isolation in this execution
  host. Static responsive/accessibility review is recorded, but no visual or E2E
  success is claimed.

## Milestone 20 — Phase 8.1 local authentication onboarding

- Replaced the dashboard's static-key integration mismatch with a dedicated,
  CLI-gated digest-only credential store shared by the dashboard API. Bootstrap
  is one-time, requires explicit local-terminal confirmation, and cannot be
  performed from an unauthenticated browser.
- Added `warden auth setup/status/issue/list/revoke/logout`, expiry/revocation
  enforcement for session-backed requests, browser sign-out, a first-time setup
  screen, and an isolated `start-warden.ps1 -Demo` Northstar viewer environment.
- Regression: **66 passed, 1 skipped, 1 warning in 64.75s**; frontend: 3 files,
  8 passed; strict TypeScript and production build passed. Browser UI rendering
  was observed, but it was connected to a pre-change backend process and safely
  showed an API error until restart; no secret was entered.
