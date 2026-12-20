# Teach me Phase 3

## The core idea

An AI agent can choose what to ask for, but Your Warden chooses whether a registered tool may run. This matters because an AI can be mistaken or fooled by a hidden instruction. A gateway is the checkpoint before a tool. An adapter is the small piece of code that knows how to operate one resource, such as a filesystem. The policy engine is the deterministic rulebook at the checkpoint.

MCP is the protocol language used by a client and server. The **client** asks “what tools do you have?” and “call this tool with these arguments.” The **server** advertises tools and returns results. In this project, `mcp_client_demo.py` speaks MCP over stdio to a separate `mcp_real_server.py` process. That server does not decide policy itself; it sends every request to `EnforcementGateway`.

## Authentication versus authorization

Authentication proves which local credential was presented. `LocalCredentialStore` compares a digest of it to its local records and checks expiry/revocation. Authorization happens next: `PolicyEngine` checks whether that trusted identity's role can read this workspace and file. A valid credential is not permission to do everything.

## Filesystem request trace

1. Start in `mcp_real_server.py` or `demo_real.py`.
2. The credential is checked in `identity.py`.
3. `gateway.py` calls `validation.py`, which canonicalizes the relative path inside an assigned workspace and computes a digest.
4. `policy.py` picks the first matching YAML rule or default deny.
5. Only an allow or consumed approval calls `RealFilesystemAdapter.execute` in `adapters.py`.
6. The adapter rechecks components, rejects links/reparse points, opens read-only, verifies a regular bounded file, and reads UTF-8.
7. `audit.py` records only safe metadata, then the MCP client gets a structured response.

## How to debug independently

Run `python demo_real.py` first. A denial prints the policy rule and explanation. Use `python -m pytest -q` to reproduce automated checks. If an MCP issue occurs, run `python mcp_client_demo.py`; it proves initialization, discovery, invocation, and shutdown independently from an LLM. For a policy problem, compare `policies/real_filesystem_demo.yaml` against the `file_name` and `extension` placed in `validation.py` canonical arguments. Never paste a real credential or personal document into a test.

## Ten interview questions and answers

1. **What is an enforcement point?** The place that must approve an action before the adapter runs: `EnforcementGateway.handle`.
2. **Why are model safety rules insufficient?** They are judgement; they cannot stop a separate unmanaged tool call. Deterministic adapter mediation can.
3. **What is default deny?** If no policy rule matches, deny the request instead of guessing it is safe.
4. **Why digest a request for approval?** It binds approval to exact canonical arguments so changed paths cannot reuse it.
5. **Why use canonical paths?** `../` and links can disguise a location; normalized containment makes the intended boundary checkable.
6. **What does a reparse point mean on Windows?** A filesystem object that can redirect path interpretation, similar to a junction or link; it needs special caution.
7. **Why check file size before reading?** It prevents an agent request from consuming unexpected memory or time.
8. **Why is the audit chain not perfect?** A local administrator can rewrite the database and recompute hashes.
9. **How does MCP differ from a function call?** MCP sends standard protocol messages between client and server processes; the end-to-end test proves this transport.
10. **What is the biggest remaining security limitation?** A direct tool outside Your Warden bypasses its boundary completely.

## Five coding exercises

1. Add a policy rule that allows `.md` files only in a separate synthetic workspace, then test default deny for `.txt`.
2. Add a maximum line-count check to `RealFilesystemAdapter` and test a file that exceeds it.
3. Add a safe audit query filtered by session ID without returning document text.
4. Write a test where two reviewer threads attempt approval and show the request is consumed only once.
5. Build a fake network adapter that stores request hashes only, then add a policy requiring approval for every destination.
