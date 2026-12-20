# Requirement profile templates

These five YAML files are starter templates, not an assertion that each control exists in every tool:

- `individual-developer`: minimal local least-privilege baseline.
- `student-development-team`: review separation for a shared project.
- `software-agency`: evidence and workspace controls for client work.
- `confidential-client`: high-sensitivity profile that keeps unsupported OS lifecycle isolation visible as `UNVERIFIED`.
- `read-only-research-assistant`: narrow mediated reads.

Every profile requirement contains an ID, category, severity, expected state, title, and explanation. Validation rejects unknown fields, duplicate IDs, and unsupported categories/severities/expected states. A profile requirement without a check is not removed; the engine reports it as `UNVERIFIED`.
