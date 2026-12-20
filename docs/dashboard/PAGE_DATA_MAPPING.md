# Page-to-data mapping

| Page | Endpoints | Permission | Empty / unsupported state |
|---|---|---|---|
| Overview | `overview`, `overview/verification`, `overview/activity` | viewer | No local evidence yet |
| Verification centre | `verifications`, results, evidence | viewer; reviewer to create | No run / profile error |
| Agent integrations | `integrations`, `assessments` | viewer; reviewer to assess | Declaration-only; runtime unverified |
| Requirement profiles | `profiles` | viewer | Bundled profile missing |
| Policies | `policies`, versions | reviewer | Policy unavailable |
| Approvals | approval list/detail/action | reviewer | No approvals / expired transition |
| Audit explorer | `audit`, summary, integrity | reviewer | No audit events |
| Configuration drift | `history`, `comparisons` | viewer | No persisted comparisons |
| Resource isolation | `isolation/status`, evidence | viewer | Unverified/no current service |
| Reports | `reports`, download | viewer | No generated reports |
| System diagnostics | `system/status`, diagnostics | viewer | Local service unavailable |
| Settings | profiles + local session UI | reviewer for mutation | No remote settings store |

Tables use `limit`/`offset`; audit supports `approval_id`, `decision`, and
`tool_name` filters. Each page needs loading, empty, error, and unverified
states rather than invented data.
