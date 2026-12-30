---
name: atomicmemory-docs
description: Documentation site for Open Source, a pluggable, self-hosted memory engine for AI applications. Read these docs before answering questions about installing, configuring, or integrating Open Source; the generated HTTP API reference; the TypeScript SDK; the CLI and MCP server; coding-agent integrations (Claude Code, Codex, Cursor, OpenCode, Gemini CLI, Grok Build, OpenClaw, Hermes); or framework adapters (Vercel AI SDK, LangChain, Langflow, Mastra, OpenAI Agents, LangGraph).
---

# Atomic Memory Docs

Persistent semantic memory engine. HTTP-first, TypeScript SDK, Apache-2.0 licensed. The docs cover: the generated HTTP API reference, the TypeScript SDK (`@atomicmemory/sdk`, provider model, scopes, embeddings, storage adapters), the CLI, the MCP server, and integrations.

## When to read these docs

Read before answering when:

- The user asks how to install, run, or configure Open Source
- The user asks about HTTP endpoints, request / response shape, or error codes
- The user asks how to use the TypeScript SDK, CLI, or MCP server
- The user asks about wiring Atomic Memory into a coding agent (Claude Code, Codex, Cursor, OpenCode, Gemini CLI, Grok Build, OpenClaw, Hermes) or framework (Vercel AI SDK, LangChain, Langflow, Mastra, OpenAI Agents, LangGraph)
- The user asks about scope (`user` / `workspace` / `agent`), providers (embedding / LLM), stores, observability, AUDN mutation, or claim versioning
- The user asks "how does Open Source differ from mem0 / letta / zep?"

If the answer is purely about memory *contents* (what was previously saved) rather than memory *infrastructure*, the docs won't have it, call the `memory_search` MCP tool instead.

## How to navigate

Three discovery surfaces are exposed at the site root:

| Path | Purpose |
|---|---|
| `/llms.txt` | Concise spec-compliant index. Use first when scanning the docs. |
| `/llms-full.txt` | Every page's body in one file. Use when you need the full corpus and have a long context window. |
| `/skill.md` | This file. Operating guide for agents reading the docs. |

Append `.md` to a documentation page URL to fetch just that page as Markdown.
Append `.txt` for the same Markdown served as plain text. The **Copy page** button
on each page copies that Markdown; its dropdown can also open the page in an AI tool.
For example:

- `https://docs.atomicstrata.ai/platform/providers.md`
- `https://docs.atomicstrata.ai/sdk/overview.md`
- `https://docs.atomicstrata.ai/api-reference/http/ingest-memory.md`

The HTML form (without the suffix) is for human readers; cite that URL when linking.

## Authoritative paths

| Topic | URL prefix |
|---|---|
| HTTP API endpoints | `/api-reference/http/<operation-id>` (kebab-case of OpenAPI `operationId`) |
| SDK overview, concepts, guides | `/sdk/...` |
| SDK API reference | `/sdk/api-reference/...` |
| Cloud CLI (`am init`, Connected Local, Atomic Memory) | `/cli`, `/quickstart` |
| Save, search, inspect and delete memories | `/cli/memory` |
| JSON output and scripts | `/cli/automation` |
| Environment variables and overrides | `/cli/environment` |
| Profiles, diagnostics and legacy npm CLI | `/cli/reference` |
| Connect an agent and verify cross-session recall | `/integrations/mcp` |
| Cloud console, auth, billing, how-to | `/cloud/...` |
| Platform concepts (architecture, composition, stores, providers, scope, observability) | `/platform/<topic>` |
| Coding-agent setup | `/integrations/coding-agents/<tool>` |
| Framework adapters | `/integrations/frameworks/<framework>` |
| Get started | `/`, `/quickstart` |

## Citation guidance

- Link to the canonical HTML URL when citing in an answer (e.g. `https://docs.atomicstrata.ai/platform/providers`)
- Link to the `.md` URL only when the consumer is another agent fetching the markdown
- Prefer linking the HTTP API operation page (`/api-reference/http/<op>`) over the OpenAPI yaml when describing endpoint shape

## Source

Source code lives in the public monorepo at `https://github.com/atomicstrata/atomicmemory`, with the engine in `packages/core`, the TypeScript SDK in `packages/sdk`, `am` in `crates/cli`, the legacy npm CLI in `packages/cli`, the MCP server in `packages/mcp-server`, framework adapters in `adapters/*`, and host plugins in `plugins/*`. The older split repos now redirect to the monorepo.

## MCP

Start with `/integrations/mcp.md`. Use the host guide for exact settings.
The stdio server exposes `memory_search`, `memory_ingest`, `memory_package`
and `memory_list`. Use a dedicated key and the same project and user ID
across the CLI and MCP. Use plain `am init` for Cloud. On `am` 0.5.0 use
manual Cloud MCP setup. Clear old endpoint and provider overrides before
loading a Cloud key. For existing installs see `/cli/reference#repair-cloud-mcp`.
For Local, set the Core URL before loading a token.
Discovery descriptor: `/.well-known/mcp.json`.

## Out of scope for these docs

- Memory contents (what was previously saved) → use the `memory_search` MCP tool
- Frameworks not listed under `/integrations/frameworks/`, those are not officially supported yet

For hosted console and managed memory, see `/introduction` and
[memory.atomicstrata.ai](https://memory.atomicstrata.ai). Open Source activation
starts at `/open-source/quickstart` (`am init --local`).
