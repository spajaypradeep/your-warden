# Security guarantees review

| Guarantee | Status | Evidence / limitation |
|---|---|---|
| Default deny | Implemented | first-match policy, unmatched requests denied |
| Human approval binding | Implemented | requester/tool/digest/version/expiry and atomic consume |
| Capability subject/resource/op/audience/expiry/version | Implemented | EdDSA JWT verification in resource service |
| Capability revocation and single use | Implemented | service-side SQLite state transaction |
| Adapter cannot run after denied policy | Implemented | execution-count tests |
| Resource service independent check | Implemented at code level | direct missing/forged/revoked capability tests deny before read |
| Separate OS process and mount enforcement | Partially implemented | Docker scaffold only; runtime validation pending |
| Windows OS-backed service identity | Proposed | manual administrator configuration required |
| Tamper-proof audit | Proposed | local hash chain detects changes but privileged rewrite remains possible |
| Universal agent containment | Not guaranteed | unmanaged direct tools remain outside boundary |

## Phase 7.5 update

| Guarantee | Status | Evidence / limitation |
|---|---|---|
| Approval requested/granted/rejected/expired/revoked/consumed evidence | Implemented and tested | durable SQLite outbox projects idempotently into audit hash chain |
| Audit outage before approved adapter execution | Implemented and tested | consumption is retained but adapter fails closed when projection cannot complete |
| API browser session | Implemented for local development | short-lived in-memory HttpOnly loopback session; not production auth |
| Docker isolation | Configuration implemented | compose syntax tested; daemon runtime inaccessible in this environment |
| Windows identity isolation | Not implemented | requires administrator-created account/ACL/service validation |
