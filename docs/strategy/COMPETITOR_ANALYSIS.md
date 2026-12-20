# Competitor analysis

Research date: 20 December 2026. This document uses public pages only. “Not documented in the reviewed source” means unverified, not absent.

| Product | Confirmed positioning/capability | Deployment/pricing evidence | Relationship to Your Warden |
|---|---|---|---|
| MCP Authz Gateway | YAML tool/argument policy, approval, short-lived grants, redaction, rate limits, hash-chain audit; stdio wrapper | Local Python tool; public repository uses Business Source License | Strong overlap in gateway controls; Your Warden must not claim a novel basic gateway |
| PortcullisMCP | Authorization gateway with policy checks, human escalation, audit, identity/secret separation | Go plus Docker demo; commercial enterprise support stated | Strong runtime control alternative; Your Warden should complement with portable verification evidence |
| Permit MCP Gateway | Per-person/tool authorization, consent/trust ceiling, audit; optional LLM Guardian | Hosted, customer-controlled and enterprise on-premise stated; Community limits documented | Broad managed authorization alternative; Your Warden's hypothesis is local verification across declared controls |
| agentgateway | MCP-native proxy/configuration modes and broader agent gateway material | Binary/config-driven product; details need per-version confirmation | Adjacent connectivity/guardrail layer, not proven verification competitor from reviewed pages |
| agentsh | Runtime file/network/process interception, deterministic policy and audit | Linux/macOS security modes; Python/npm SDKs; Apache 2.0 stated | Stronger execution boundary on supported OSes; Your Warden cannot claim equivalent syscall containment |
| Docker MCP Gateway | Containerized MCP lifecycle, routing, credentials, access controls, tracing | Docker Desktop/Engine; some AI Governance features invite-only/beta | Complementary isolation/operations route; Phase 4 Compose scaffold is much less mature |
| Amazon Bedrock AgentCore | Managed runtime, identity, gateway, policy, observability/evaluation | AWS managed platform | Enterprise platform alternative; Your Warden targets zero-cost local verification first |
| Arcade | Agent runtime with JIT user permissions, credential isolation, audit/tool lifecycle | Cloud, VPC, on-premises or air-gapped claims | Broad actions runtime; differentiation must be verification workflow rather than generic authorization |
| Mintive | Agent identities, scoped tools, audit; monitoring/security documentation | SaaS platform; public marketing claims encrypted tokens and data residency | Enterprise governance alternative; independently validate claims before decisions |
| cMCP | Cedar policy gateway, claimed TEE option and signed/hardware-sealed audit chain | Open source developer preview; roadmap/status called out | Stronger attestation direction; Your Warden should not claim confidentiality/attestation |
| Claude Code controls | Native permission controls exist | Vendor-specific client feature; not tested by this project | Native alternative; configuration assessment alone cannot prove enforcement |
| OpenAI Codex controls | Sandbox and approval controls distinguish execution boundary and consent | Product-native; local sandbox docs reviewed | Native alternative; Your Warden currently makes no runtime compatibility claim |

Brand names `wardengateway.com` and `warden.blog` were supplied as overlap candidates but were not used as evidence of a direct competing product in this implementation. Legal/name review remains required before launch.

Sources: [MCP Authz Gateway](https://github.com/shubSaurabh/mcp-authz-gateway), [PortcullisMCP](https://github.com/paclabsnet/PortcullisMCP/), [Permit quickstart](https://docs.permit.io/permit-mcp-gateway/quickstart/), [agentgateway](https://agentgateway.dev/docs/standalone/latest/documentation/mcp/configuration-modes/), [agentsh](https://www.agentsh.org/docs/), [Docker MCP Gateway](https://docs.docker.com/ai/mcp-catalog-and-toolkit/mcp-gateway), [AgentCore identity](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/key-features-and-benefits.html), [Arcade](https://www.arcade.dev/get-started/mcp/), [Mintive](https://www.mintive.com/docs/intro), [cMCP](https://github.com/agentrust-io/cmcp), [Codex sandboxing](https://learn.chatgpt.com/docs/sandboxing?surface=cli).
