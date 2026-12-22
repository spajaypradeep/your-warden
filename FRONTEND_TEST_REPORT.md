# Frontend test report

## Actual results

- `npm test`: **3 files, 8 tests passed** using Vitest 4.1.12, including local
  auth-status, demo-session, and logout client route coverage.
- `npm run typecheck`: passed with `strict: true`.
- `npm run build`: passed. 2,060 modules transformed; initial JS 370.63 kB /
  111.21 kB gzip, on-demand chart chunk 396.45 kB / 109.18 kB gzip, and CSS
  12.99 kB / 3.49 kB gzip. The chart is lazy-loaded to keep it off the default
  dashboard path.
- Focused backend API suite: **8 passed, 1 existing dependency warning in
  20.77s**.

Tests cover semantic status text, empty/error evidence feedback, safe API error
normalization, cookie-enabled session status handling, fetch cancellation,
and non-sensitive preference persistence. These are unit/component checks, not
browser end-to-end proof.

The final full Python regression was **63 passed, 1 skipped, 1 existing
dependency deprecation warning in 161.94s**. The skip remains Windows symbolic
link creation without the required local permission; it has not been converted
into a pass or removed.

`npm audit` initially identified Vitest development-tool advisories and a Zod
runtime advisory. Upgrading to Vitest 4.1.12 and Zod 4.6.7 produced an approved
network audit result of **0 vulnerabilities**. A later sandbox-only advisory
lookup was DNS-blocked; it did not change the successful audit evidence.
