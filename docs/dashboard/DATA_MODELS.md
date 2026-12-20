# Dashboard data models

The API returns JSON from persisted local records or bounded computation. It
does not fabricate dashboard data when a store is empty.

```ts
type Page<T> = { items: T[]; limit: number; offset: number; total: number };
type ApiError = { error: string; message: string; request_id: string };
type VerificationResult = {
  check_id: string; result: "PASS" | "FAIL" | "WARNING" | "UNVERIFIED" | "ERROR";
  severity: string; evidence: Record<string, unknown>;
};
type Approval = {
  approval_id: string; requester_identity_id: string; tool_name: string;
  policy_version: string; status: string; created_at: string; expires_at: string;
};
type AuditEvent = {
  event_id: string; timestamp: string; correlation_id?: string;
  decision: string; rule_id: string; approval_id?: string;
  execution_status: string; event_hash: string;
};
```

Approval lifecycle events carry a stable source event ID, previous/resulting
state, actor, correlation ID, policy version, sanitized reason and projection
status. Their audit projection has decisions such as `APPROVAL_GRANTED`.
