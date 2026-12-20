# Phase 8 master checklist

This living record distinguishes verified product work from blocked environment
work. The React UI is a local evidence viewer and reviewer console; it is not a
second policy engine or a production identity system.

## Phase 8A — foundation

- [x] Read Phase 7.5 handover, dashboard contract, API implementation and OpenAPI.
- [x] Record backend baseline: 63 passed, 1 skipped, 1 warning in 41.56s.
- [x] Create `codex/phase8-dashboard` from the preserved Phase 7.5 checkpoint.
- [ ] Create strict React/TypeScript/Vite project and install available dependencies.
- [ ] Implement design tokens, original logo, shell, routing and preferences.
- [ ] Implement typed API client, session bootstrap and real connectivity.
- [ ] Create Phase 8A checkpoint.

## Phase 8B — connected product pages

- [ ] Overview and verification centre/detail.
- [ ] Integrations and explicit configuration assessment.
- [ ] Profiles and read-only policies.
- [ ] Approval review, audit explorer and drift history.
- [ ] Isolation, reports, diagnostics and settings.
- [ ] Command palette, empty/error/permission states and synthetic-demo guidance.
- [ ] Create Phase 8B checkpoint.

## Phase 8C — quality and handover

- [ ] Responsive, keyboard and reduced-motion refinement.
- [ ] Unit/type/lint/build validation where dependencies permit.
- [ ] Backend regression and browser/API integration validation where available.
- [ ] Visual rendering/screenshot review where browser tooling is available.
- [ ] Launcher, documentation, learning guide, final report and final checkpoint.

## Known environment constraints at start

- Docker Desktop daemon access and PyPI DNS were already blocked in Phase 7.5;
  they will not be retried without a changed environment.
- npm package availability is being investigated. No frontend build or visual
  validation will be claimed unless it actually runs.
