# Phase 5 checklist

| Requirement group | Status | Evidence |
|---|---|---|
| Existing code/docs read; baseline test run | Complete | 42 passed, 1 skipped before Phase 5 |
| Isolated Git checkpoint | Complete | `5b9084d` on `codex/phase5-verification` |
| Verification result models/engine | Complete | `warden_v2/verification.py` |
| Five YAML templates | Complete | `profiles/` |
| Synthetic verification checks | Complete, bounded | Native categories in `VERIFICATION_ENGINE.md` |
| CLI | Complete via Python/Windows launcher | `warden.py`, `warden.cmd` |
| JSON/Markdown/HTML report | Complete | `warden_v2/reporting.py` |
| Drift/baseline comparison | Complete | `compare` and `--baseline` |
| Integration registry | Complete, no external claim | `warden_v2/integrations.py` |
| Northstar demo | Complete | `warden demo`, `examples/northstar/` |
| GitHub Actions example | Complete | `examples/ci/github-actions-synthetic.yml` |
| Competitor/strategy research | Complete as dated public-doc research | `docs/strategy/` |
| Startup/founder learning material | Complete | `docs/strategy/`, `docs/TEACH_ME_PHASE_5.md` |
| Real third-party runtime validation | Pending | Must be explicit/opt-in and separately tested |
| OS process isolation/Windows service identity | Pending | Deliberately reported as unverified |
