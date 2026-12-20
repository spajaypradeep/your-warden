# Phase 8 dashboard requirements

The React + TypeScript dashboard must be an evidence viewer and trusted
reviewer console, not a second policy engine or direct tool executor.

- Use `/api/v1` and generated types.
- Preserve `PASS`, `FAIL`, `WARNING`, and `UNVERIFIED` separately.
- Separate provider configuration observations from native verification.
- Require reviewer authorisation before approval actions or verification runs.
- Render evidence as escaped text and support report download.
- Make absent/unsupported isolation evidence visible.
- Do not add cloud telemetry, external fonts, paid APIs, or public hosting.

Phase 8 must not claim Windows ACL or Docker runtime isolation without new
recorded runtime evidence.
