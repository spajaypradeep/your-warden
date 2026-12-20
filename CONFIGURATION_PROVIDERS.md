# Configuration providers

| Provider | Explicit input | Declared inventory | Runtime claim |
|---|---|---|---|
| Claude Code | JSON settings | permissions allow/ask/deny | RUNTIME_UNVERIFIED |
| OpenAI Codex | TOML config | approval, sandbox, writable-root count, MCP names | RUNTIME_UNVERIFIED |
| Gemini CLI | JSON settings | folder trust, confirmation, sandbox, MCP names | RUNTIME_UNVERIFIED |
| Generic | JSON/YAML | shape-only inventory | RUNTIME_UNVERIFIED |

Parsers never execute imported commands, resolve environment variables, discover files, or export secret values. Sources: [Claude Code settings](https://code.claude.com/docs/en/settings), [Codex configuration](https://developers.openai.com/docs/config-file/config-basic), and [Gemini CLI configuration](https://github.com/google-gemini/gemini-cli/blob/main/docs/reference/configuration.md), researched 20 December 2026.
