# Dashboard user guide

Start with Overview to see actual stored verification counts, report count,
approval states, and boundary limitations. Empty cards mean the local API has
no evidence; they are not demonstration placeholders.

- **Verification Centre:** reviewers select a bundled profile and run the real
  synchronous verifier. Open a stored run to filter results and inspect safe
  evidence.
- **AI Integrations:** choose a configuration explicitly. The inventory says
  `RUNTIME_UNVERIFIED` because it only parses declarations.
- **Profiles and policies:** profiles are read-only. Policy and audit data are
  reviewer-only because the FastAPI contract protects them.
- **Approvals:** reviewer actions call the request-bound backend lifecycle;
  terminal states are disabled and are never changed optimistically.
- **Audit, Drift, Isolation, Reports:** each uses persisted API data and gives
  an explanatory empty state when data or a capability is unavailable.
- **Diagnostics and Settings:** diagnostics are sanitized. Settings save only
  display preferences, never credentials or cookie contents.

Use `Ctrl+K` (or `Cmd+K`) for supported navigation, theme toggle, and refresh.
Use the sidebar collapse control or the mobile navigation button as appropriate.

The Northstar demonstration remains a CLI-prepared synthetic environment:
`warden demo full --output-dir .\work\northstar-phase8`. It produces synthetic
evidence for review but the dashboard deliberately does not import or invent
that data in an empty API state.
