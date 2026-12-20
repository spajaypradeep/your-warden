# Privacy

No telemetry, cloud service, paid API, or automatic configuration discovery is used. Only a path explicitly supplied to `warden assess` or `warden verify --config` is read. Reports exclude credentials, access tokens, secrets, raw documents, request bodies, and absolute personal paths. Review evidence before sharing.
# Phase 7.5 privacy update

The dashboard API stores only local synthetic evidence, redacted configuration
inventories, hashes, and bounded metadata. It does not store raw documents,
request payloads, capabilities, bearer values, or credentials in audit/API
responses. Provider configuration must be explicitly supplied; no personal
directory discovery occurs. There is no telemetry, remote font, analytics, paid
API, or cloud dependency in this prototype.
