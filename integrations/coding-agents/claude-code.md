# Claude Code

Give Claude Code persistent memory across sessions. Once connected, save a sample preference and [verify recall in a fresh chat](/integrations/coding-agents/claude-code/cloud#4-verify) with Atomic Memory Hosted Cloud.

The Claude Code plugin is discovered from the public Atomic Memory monorepo. Source and development live in [`plugins/claude-code`](https://github.com/atomicstrata/atomicmemory/tree/main/plugins/claude-code).

Atomic Memory integrates with Claude Code through the shared MCP server, a memory protocol skill, and Claude-specific lifecycle hooks.

## Start with Hosted Cloud

Hosted Cloud is the default path and requires no Docker or model-provider key. Complete the [Atomic Memory quickstart](/quickstart), then follow [Claude Code Cloud](/integrations/coding-agents/claude-code/cloud) to choose MCP tools alone or the plugin with automatic prompt retrieval and capture.

## Or choose Connected Local

To keep memories in Core on your machine, use [Claude Code Local](/integrations/coding-agents/claude-code/local). Connected Local adds Docker and provider setup but keeps the same MCP tools, skill, and lifecycle hooks.
