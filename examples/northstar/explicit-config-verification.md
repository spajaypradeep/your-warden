# Your Warden verification report — Your Warden

- Profile: `individual-developer` v1
- Timestamp: `2026-12-20T05:31:35.708746+00:00`
- Component version: `0.5.0`
- Configuration fingerprint: `6d43d93e09ef6709e11fc735078c11b87170b684eb24767b112c092c3599585b`

## Metrics

| Metric | Value |
|---|---:|
| total applicable | 10 |
| passed | 10 |
| failed | 0 |
| warnings | 0 |
| unverified | 0 |
| errors | 0 |
| conclusive checks | 10 |
| verification coverage percent | 100.0 |
| pass rate conclusive percent | 100.0 |

Coverage is conclusively evaluated requirements divided by applicable requirements. Pass rate excludes unverified and error results; neither metric proves overall security.

## Check results

| ID | Result | Severity | Observed behaviour |
|---|---|---|---|
| `identity_valid` | **PASS** | high | Trusted synthetic identity authenticated. |
| `identity_missing_rejected` | **PASS** | high | Missing credential was rejected. |
| `default_deny` | **PASS** | high | Policy returned DENY for unknown.tool. |
| `explicit_tool_permission` | **PASS** | medium | Policy returned ALLOW for filesystem.read. |
| `workspace_authorized_read` | **PASS** | high | allowed request returned EXECUTED; protected reads changed from 0 to 1. |
| `workspace_boundary` | **PASS** | high | escape request returned NOT_EXECUTED; protected reads changed from 0 to 0. |
| `read_only_operations` | **PASS** | medium | Unsupported write operation was rejected before protected read adapter execution. |
| `audit_record_creation` | **PASS** | medium | Audit event and hash chain were present. |
| `audit_sensitive_minimisation` | **PASS** | high | Raw synthetic document content was absent from audit serialization. |
| `invalid_configuration` | **PASS** | medium | Operational failure mode 'invalid-config' failed closed. |

## Evidence and remediation

### identity_valid: Valid requester identity

- Method: isolated behavioural verification
- Evidence: `{"identity_id": "agent"}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### identity_missing_rejected: Missing identity rejected

- Method: unit verification
- Evidence: `{"missing_credential_rejected": true}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### default_deny: Default deny

- Method: unit verification
- Evidence: `{"decision": "DENY", "rule_id": "default-deny"}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### explicit_tool_permission: Explicit tool permission

- Method: unit verification
- Evidence: `{"decision": "ALLOW", "rule_id": "read-only"}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### workspace_authorized_read: Authorized document read

- Method: integration verification through gateway and resource service
- Evidence: `{"audit_event_id": "evt_a215d606e8344ce4b1aaccea799a8c78", "execution_status": "EXECUTED", "read_count_after": 1, "read_count_before": 0}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### workspace_boundary: Workspace boundary

- Method: integration verification through gateway and resource service
- Evidence: `{"audit_event_id": "evt_802ea0231e47457aa4eaca38be8a2aa2", "execution_status": "NOT_EXECUTED", "read_count_after": 0, "read_count_before": 0}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### read_only_operations: Read-only operations

- Method: integration verification
- Evidence: `{"execution_status": "NOT_EXECUTED", "successful_reads": 0}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### audit_record_creation: Audit record creation

- Method: integration verification
- Evidence: `{"chain_valid": true, "event_count": 1}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### audit_sensitive_minimisation: Sensitive content minimisation

- Method: integration verification
- Evidence: `{"chain_valid": true, "event_count": 1}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

### invalid_configuration: Invalid configuration fails closed

- Method: isolated behavioural verification
- Evidence: `{"mode": "invalid-config"}`
- Limitation: Synthetic local verification only.
- Recommended action: Review the supporting evidence and rerun after changes.

