# Reviewer demonstration

Run:

```powershell
.\.venv\Scripts\python.exe demo_phase4.py
.\.venv\Scripts\python.exe mcp_phase4_client.py
```

The simulated agent is deterministic: it asks for operations whether or not they are authorized. This is the distinction from V1: V1 tried to persuade a model to inspect content; Your Warden now controls whether a protected adapter/service accepts a capability.

| Scenario | Expected evidence |
|---|---|
| Permitted `approved.txt` | `ALLOW`, `EXECUTED`, resource read count 1 |
| Unsupported `blocked.bin` | `DENY`, `NOT_EXECUTED`, count unchanged |
| `restricted.txt` | `REQUIRE_APPROVAL`, count unchanged |
| Approved restricted document | `EXECUTED`, count increases exactly once |
| Expired capability | service rejects before read |
| Revoked capability | service rejects before read |
| Forged/missing capability | service rejects before read |
| Audit | event IDs printed; content absent; chain verifies |

The local demonstration is simulated code-level isolation. Only a separately deployed resource service with a dedicated OS identity and mount/ACL provides operating-system-enforced isolation. The Docker scaffold is unvalidated.
