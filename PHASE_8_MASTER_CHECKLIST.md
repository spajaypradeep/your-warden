# Phase 8 master checklist

This living record distinguishes verified product work from blocked environment
work. The React UI is a local evidence viewer and reviewer console; it is not a
second policy engine or a production identity system.

## Phase 8A — foundation

- [x] Read Phase 7.5 handover, dashboard contract, API implementation and OpenAPI.
- [x] Record backend baseline: 63 passed, 1 skipped, 1 warning in 41.56s.
- [x] Create `codex/phase8-dashboard` from the preserved Phase 7.5 checkpoint.
- [x] Create strict React/TypeScript/Vite project using installed dependencies only.
- [x] Implement design tokens, original logo, shell, routing and preferences.
- [x] Implement typed API client, session bootstrap and real connectivity.
- [x] Create Phase 8A checkpoint (`360b748`).

## Phase 8B — connected product pages

- [x] Overview and verification centre/detail.
- [x] Integrations and explicit configuration assessment.
- [x] Profiles and read-only policies.
- [x] Approval review, audit explorer and drift history.
- [x] Isolation, reports, diagnostics and settings.
- [x] Command palette, empty/error/permission states and synthetic-demo guidance.
- [x] Create Phase 8B checkpoint (`98d248e`).

## Phase 8C — quality and handover

- [x] Responsive, keyboard and reduced-motion refinement by static implementation review.
- [x] Unit/type/build validation with installed dependencies.
- [x] Focused backend API integration validation; full backend regression retained as recorded baseline.
- [ ] Visual rendering/screenshot review: blocked by execution-host loopback isolation; no claim made.
- [x] Launcher, documentation, learning guide, final report and final checkpoint.

## Known environment constraints at start

- Docker Desktop daemon access and PyPI DNS were already blocked in Phase 7.5;
  they will not be retried without a changed environment.
- npm package availability is being investigated. No frontend build or visual
  validation will be claimed unless it actually runs.
