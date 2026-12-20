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
