# Beginner guide

## Gateway and policy engine

A gateway is a guard at the door to a tool. Instead of an AI program directly opening a file or sending a request, it asks the gateway first. A policy engine is the guard's rulebook: “students may read their project folder,” “only this destination is allowed,” or “a commit needs a reviewer.”

MCP (Model Context Protocol) is a way for an AI application to list and call tools. Your Warden's Phase 3 MCP server is not trusted to make security decisions. It turns an MCP call into a request to the same `EnforcementGateway` used by FastAPI.

```mermaid
flowchart LR
  M[Model chooses a tool request] --> G[Gateway]
  G --> C[Canonicalize arguments]
  C --> P[Policy rulebook]
  P -->|allow| T[Protected adapter runs]
  P -->|deny| D[Tool never runs]
  P -->|approval| R[Separate reviewer]
```

Independent enforcement matters because the model can be wrong, distracted, or tricked by a prompt injection. It can ask to send a secret to an attacker, but it cannot make the gateway's `http.post` adapter run when no policy rule allows the destination.

## How requests travel

1. A local key identifies the requester; its role comes from local configuration, not request JSON.
2. `validation.py` checks the tool shape. File requests use a workspace name and relative path, never a trusted arbitrary path.
3. The validator resolves the path under the configured workspace and makes a SHA-256 request digest.
4. `policy.py` chooses the first matching rule or default deny.
5. `gateway.py` writes a safe audit event. Only allow, or a consumed matching approval, reaches `adapters.py`.
6. The adapter executes only after allow or approval. Tests inspect adapter counters to prove denials did not execute.

## Run and debug

Run `demo.py` for the Phase 2 mock flow, `demo_real.py` for actual synthetic filesystem reads, and `mcp_client_demo.py` for the separate MCP client/server flow. Run `pytest -q` to prove behavior automatically. If a request is unexpectedly denied, read its `rule_id` and explanation, then inspect the YAML policy and canonical request requirements. If an approval is denied, check that requester, tool, arguments, policy version, expiry, and single-use state have not changed.

The SQLite file lives under `.local_state` for API runs or a temporary directory for the demo. It is safe synthetic state, but do not treat it as a secure production audit vault.
