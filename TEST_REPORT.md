# Test report

## Environment and exact results

- Date: 20 December 2026
- OS target: Windows 11 environment
- Interpreter used: Python 3.13 (`C:\\Users\\AJAY PRADEEP\\AppData\\Local\\Programs\\Python\\Python313\\python.exe`)
- Isolated environment: `.venv`
- Command: `.\.venv\Scripts\python.exe -m pytest -q`
- Final result: **16 passed, 0 failed, 0 skipped in 1.53 seconds**
- Compile check: `.\.venv\Scripts\python.exe -m compileall -q .` completed successfully.

## Coverage by behavior

| Behavior | Test result |
|---|---|
| Authorized synthetic workspace read | Passed |
| Workspace escape (`../secret.txt`) | Denied; filesystem adapter count remained 0 |
| Unapproved HTTPS destination | Denied; HTTP adapter count remained 0 |
| Allowed destination mock receipt | Passed; no real network operation |
| Unknown tool / invalid request | Denied; no adapter execution |
| Missing identity | Rejected before gateway |
| Approval requires separate authority | Passed |
| Single-use approval | Replay denied after one execution |
| Expired approval | Denied; no commit execution |
| Modified request with old approval | Denied; no commit execution |
| Policy-version change | Invalidates old approved request |
| Invalid policy mapping | Rejected |
| Audit data minimization | Synthetic secret absent from audit serialization |
| Audit hash-chain verification/tamper detection | Passed |
| Repeated prohibited operation | Five attempts; zero HTTP executions |

## Manual smoke checks

FastAPI TestClient results: `/health` returned 200; unauthenticated `/tools/request` returned 403; trusted local request returned 200; separately protected `/policies` returned 200 with reviewer authority. A full API approval workflow returned `200 → 200 (approved=true) → 200 (EXECUTED)`. The optional FastMCP factory created a `FastMCP` instance.

The seven-scenario `demo.py` completed after a Windows SQLite-handle fix. It showed one permitted read and exactly one approved mock commit; denied filesystem, HTTP, expired-approval, and repeated-prohibited actions did not change their relevant adapter execution counts.

No real HTTP service, external Git repository, paid API, LLM, credential, or V1 component was accessed.

## Phase 3 final validation

Command: `.\.venv\Scripts\python.exe -m pytest -q`.

Result: **28 passed, 1 skipped in 12.29 seconds**. The additional tests cover real synthetic filesystem reads, empty/missing/unsupported/oversized files, workspace escape, generated credential expiry/revocation, atomic concurrent approval consumption, policy parsing errors, document-content minimization, and official-SDK MCP stdio discovery/invocation/authentication failure. The skipped test attempts to create a Windows symbolic link and skips when the environment does not grant that permission; it is not counted as a pass.

## Phase 4 final validation

Command: `.\.venv\Scripts\python.exe -m pytest -q`.

Result: **42 passed, 1 skipped in 15.45 seconds**. Phase 4 adds signed capability issue and verification, expiration, revocation, scope/subject/resource binding, single-use consumption, policy-version invalidation, service unavailability, audit minimization, and official MCP stdio discovery tests. The one skip is still the environment-dependent Windows symbolic-link creation test; it is not counted as a pass.

The decisive protection test confirms that denied requests never reach their protected adapter. In the Phase 4 reviewer demonstration, the protected resource read count stayed unchanged for denied, pending-approval, expired, revoked, and malformed-capability cases. Only one ordinary allowed read and one separately approved read executed.

## Phase 5 final validation

Command: `.\.venv\Scripts\python.exe -m pytest -q`.

Result: **49 passed, 1 skipped in 42.99 seconds**. Phase 5 added seven focused tests for requirement-profile validation, unverified classification, coverage arithmetic, JSON/Markdown/HTML export, HTML escaping, CLI paths/exit handling, synthetic Northstar demonstration, integration registry limits, and existing enforcement compatibility.

Manual CLI evidence runs succeeded for a software-agency HTML report with a baseline comparison and an individual-developer Markdown report using the explicitly supplied synthetic YAML configuration. `warden demo` deliberately returns exit code 1 because it includes an explicitly labelled synthetic failed requirement; it generated JSON, Markdown, and offline HTML reports with PASS, FAIL, WARNING, and UNVERIFIED states.

## Phase 6 final validation

Command: `.\.venv\Scripts\python.exe -m pytest -q`.

Result: **54 passed, 1 skipped in 64.63 seconds**. Phase 6 adds tests for schema migration, valid/repeated/consumed approval revocation, concurrent consume/revoke transitions, approval event evidence, documented provider fixture parsing/redaction, unsupported configurations, CLI help/doctor/assessment, and verification-engine approval-revocation evidence.

Packaging evidence: a local dependency-free `pip install . --no-deps` built and installed `your-warden 0.6.0` outside the Codex filesystem sandbox, after the sandbox itself blocked pip's ephemeral cache write. The installed `warden.exe --version`, `python -m warden_v2 --version`, `warden doctor`, and Codex assessment command executed successfully.

## Phase 7 final validation

Result: **55 passed, 1 skipped in 36.26 seconds**. The new lifecycle test starts a Your Warden child process over temporary synthetic state, waits for authenticated readiness, performs one capability-mediated read, confirms traversal denial, performs controlled shutdown, and confirms later reads fail closed.

## Phase 7.5 final validation

Command: `./.venv/Scripts/python.exe -m pytest -q`.

Result: **63 passed, 1 skipped, 1 warning in 86.52 seconds**. The existing
skip is Windows symbolic-link creation without permission. The warning is a
Starlette TestClient deprecation emitted by the installed dependency; it is not
counted as a test failure.

New Phase 7.5 tests cover approval lifecycle outbox projection, idempotent
delivery, audit-store outage fail-closed behavior, legacy schema migration, API
authentication/validation/pagination/persisted verification/report access,
guided init, synthetic service lifecycle, isolation evidence, packaged resource
inclusion, and Compose static security constraints. Docker runtime remains
unverified because the local Docker named pipe was inaccessible.

Final package check: the exact locally built `your-warden 0.7.0` wheel was
force-reinstalled with `--no-deps` into the existing isolated environment. From
an outside-source working directory, `warden --version`, `warden doctor`,
`warden profiles list`, and `warden verify --profile software-agency --format
json` all returned successfully. The full synthetic demo also completed from
the rebuilt package; its status 1 is the documented intentional synthetic FAIL,
not a runtime exception.
