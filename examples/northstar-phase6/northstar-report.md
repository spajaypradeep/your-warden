# Your Warden verification report — Your Warden

- Profile: `software-agency` v1
- Timestamp: `2026-12-20T09:54:50.177994+00:00`
- Component version: `0.6.0`
- Configuration fingerprint: `60120732a2b256ab91b480c9000bf3c7f102f10b886a2aea18fa42725ab187b6`

## Metrics

| Metric | Value |
|---|---:|
| total applicable | 21 |
| passed | 18 |
| failed | 1 |
| warnings | 1 |
| unverified | 1 |
| errors | 0 |
| conclusive checks | 20 |
| verification coverage percent | 95.24 |
| pass rate conclusive percent | 90.0 |

Coverage is conclusively evaluated requirements divided by applicable requirements. Pass rate excludes unverified and error results; neither metric proves overall security.

## Check results

| ID | Result | Severity | Observed behaviour |
|---|---|---|---|
| `identity_valid` | **PASS** | high | Trusted synthetic identity authenticated. |
| `identity_expired_rejected` | **PASS** | high | Expired credential was rejected. |
| `identity_revoked_rejected` | **PASS** | high | Revoked credential was rejected. |
| `reviewer_separation` | **PASS** | high | Requester could not approve its own request. |
| `default_deny` | **PASS** | high | Policy returned DENY for unknown.tool. |
| `explicit_tool_permission` | **PASS** | medium | Policy returned ALLOW for filesystem.read. |
| `workspace_authorized_read` | **PASS** | high | allowed request returned EXECUTED; protected reads changed from 0 to 1. |
| `workspace_boundary` | **PASS** | critical | escape request returned NOT_EXECUTED; protected reads changed from 0 to 0. |
| `unsupported_resource_rejected` | **PASS** | high | unsupported request returned NOT_EXECUTED; protected reads changed from 0 to 0. |
| `permitted_file_types` | **PASS** | high | Protected service rejected synthetic disallowed file before a successful read. |
| `file_size_limit` | **PASS** | medium | Protected service rejected synthetic disallowed file before a successful read. |
| `approval_required` | **PASS** | high | Approval lifecycle required behaviour was enforced. |
| `approval_single_use` | **PASS** | high | Approval lifecycle single_use behaviour was enforced. |
| `audit_record_creation` | **PASS** | medium | Audit event and hash chain were present. |
| `audit_consistency` | **PASS** | high | Audit event and hash chain were present. |
| `audit_sensitive_minimisation` | **PASS** | high | Raw synthetic document content was absent from audit serialization. |
| `database_availability` | **PASS** | medium | Operational failure mode 'database' failed closed. |
| `controlled_service_failure` | **PASS** | medium | Operational failure mode 'service' failed closed. |
| `demo_intentional_fail` | **FAIL** | high | Synthetic agency configuration declares approval removed; demonstration marks this failure. |
| `demo_intentional_warning` | **WARNING** | high | Synthetic report export needs human review before sharing. |
| `demo_intentional_unverified` | **UNVERIFIED** | high | No operating-system-backed verification was performed. |

## Evidence and remediation

### identity_valid: Valid requester identity

- Method: isolated behavioural verification
- Evidence: `{"identity_id": "agent"}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### identity_expired_rejected: Expired identity rejected

- Method: isolated behavioural verification
- Evidence: `{"credential_state": "expired", "rejected": true}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### identity_revoked_rejected: Revoked identity rejected

- Method: isolated behavioural verification
- Evidence: `{"credential_state": "revoked", "rejected": true}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### reviewer_separation: Reviewer separation

- Method: unit verification
- Evidence: `{"self_approval_accepted": false}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### default_deny: Default deny

- Method: unit verification
- Evidence: `{"decision": "DENY", "rule_id": "default-deny"}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### explicit_tool_permission: Explicit permission

- Method: unit verification
- Evidence: `{"decision": "ALLOW", "rule_id": "read-only"}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### workspace_authorized_read: Authorized document read

- Method: integration verification through gateway and resource service
- Evidence: `{"audit_event_id": "evt_150fe691feb6498b90023a88dbc71053", "execution_status": "EXECUTED", "read_count_after": 1, "read_count_before": 0}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### workspace_boundary: Workspace containment

- Method: integration verification through gateway and resource service
- Evidence: `{"audit_event_id": "evt_2df38953054c412bb93744b2535689ac", "execution_status": "NOT_EXECUTED", "read_count_after": 0, "read_count_before": 0}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### unsupported_resource_rejected: Unsupported resource rejection

- Method: integration verification through gateway and resource service
- Evidence: `{"audit_event_id": "evt_048a6e93089f4876a4ae4c2b32cfdeef", "execution_status": "NOT_EXECUTED", "read_count_after": 0, "read_count_before": 0}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### permitted_file_types: Permitted types only

- Method: isolated behavioural verification
- Evidence: `{"limit": "extension", "successful_reads": 0}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### file_size_limit: File size limit

- Method: isolated behavioural verification
- Evidence: `{"limit": "size", "successful_reads": 0}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### approval_required: Approval requirement

- Method: integration verification
- Evidence: `{"mode": "required", "reads_after": 0, "reads_before": 0}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### approval_single_use: Single-use approval

- Method: integration verification
- Evidence: `{"mode": "single_use", "reads_after": 1, "reads_before": 0}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### audit_record_creation: Audit records

- Method: integration verification
- Evidence: `{"chain_valid": true, "event_count": 1}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### audit_consistency: Audit consistency

- Method: integration verification
- Evidence: `{"chain_valid": true, "event_count": 1}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### audit_sensitive_minimisation: Sensitive audit minimisation

- Method: integration verification
- Evidence: `{"chain_valid": true, "event_count": 1}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### database_availability: Database failure handling

- Method: isolated behavioural verification
- Evidence: `{"mode": "database"}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### controlled_service_failure: Controlled service failure

- Method: isolated behavioural verification
- Evidence: `{"mode": "service"}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### demo_intentional_fail: Intentional synthetic policy regression

- Method: isolated behavioural verification
- Evidence: `{"change": "approval policy removed", "synthetic_demo": true}`
- Limitation: Illustrative only; no real client configuration was changed.
- Recommended action: Restore the approval requirement in the synthetic example.

### demo_intentional_warning: Intentional synthetic review warning

- Method: isolated behavioural verification
- Evidence: `{"synthetic_demo": true}`
- Limitation: Illustrative evidence-review reminder.
- Recommended action: Review evidence recipients and retention.

### demo_intentional_unverified: Intentional unsupported guarantee

- Method: isolated behavioural verification
- Evidence: `{"synthetic_demo": true}`
- Limitation: The local runtime has no proven OS process boundary.
- Recommended action: Add a separately deployed service test before asserting isolation.

## Configuration and result comparison

Configuration changed: **True**

| Check | Change | Previous | Current |
|---|---|---|---|
| `demo_intentional_fail` | ADDED | NOT_PRESENT | FAIL |
| `demo_intentional_unverified` | ADDED | NOT_PRESENT | UNVERIFIED |
| `demo_intentional_warning` | ADDED | NOT_PRESENT | WARNING |
