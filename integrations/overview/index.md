# Integrations

Choose a [coding agent](#coding-agents) or [framework](#frameworks). To save a memory in your terminal and recall it in a new agent session, follow [Connect an agent with MCP](/integrations/mcp).

## Coding agents

| Integration | Best for | Status | Docs |
| --- | --- | --- | --- |
| Claude Code | MCP tools alone or the plugin with a memory skill and automatic capture. | Cloud or Local | [Cloud](/integrations/coding-agents/claude-code/cloud) · [Local](/integrations/coding-agents/claude-code/local) |
| Codex | MCP tools and an optional memory protocol skill for task-start recall and handoffs. | Cloud or Local | [Cloud](/integrations/coding-agents/codex/cloud) · [Local](/integrations/coding-agents/codex/local) |
| OpenClaw | Published plugin with embedded MCP tools and a memory skill bundle for cross-channel agent memory. | Cloud or Local | [Cloud](/integrations/coding-agents/openclaw/cloud) · [Local](/integrations/coding-agents/openclaw/local) |
| Hermes Agent | Native Python memory provider with prefetch, turn sync, and explicit tools. | Cloud or Local | [Cloud](/integrations/coding-agents/hermes/cloud) · [Local](/integrations/coding-agents/hermes/local) |
| Cursor | MCP tools plus Cursor rules for durable memory behavior. | Cloud or Local | [Cloud](/integrations/coding-agents/cursor/cloud) · [Local](/integrations/coding-agents/cursor/local) |
| OpenCode | Configure a local MCP server in OpenCode V2. | Cloud or Local | [OpenCode setup](/integrations/coding-agents/opencode) |
| Gemini CLI | Connect through user settings in `settings.json`. | Cloud or Local | [Gemini CLI setup](/integrations/coding-agents/gemini-cli) |
| Grok Build | Register a user-level server with `grok mcp add`. | Cloud or Local | [Grok Build setup](/integrations/coding-agents/grok-build) |

## Frameworks

| Integration | Best for | Status | Docs |
| --- | --- | --- | --- |
| Vercel AI SDK | User-scoped search and ingest tools for `generateText` and `streamText` with Cloud or local Core, plus opt-in retrieval and ingest helpers. | `@atomicmemory/vercel-ai` (npm); `/tools` available in `0.2.0` and later. | [Overview](/integrations/frameworks/vercel-ai-sdk) · [Cloud](/integrations/frameworks/vercel-ai-sdk/cloud) · [Local](/integrations/frameworks/vercel-ai-sdk/local) |
| OpenAI Agents SDK | Memory-aware `run()` flows and optional function tools. | Cloud or Local | [Cloud](/integrations/frameworks/openai-agents/cloud) · [Local](/integrations/frameworks/openai-agents/local) |
| LangChain (JS) | User-scoped memory search and ingest tools for LangChain agents, plus helpers for application-controlled memory. | `@atomicmemory/langchain` (npm); supports LangChain 1.x and Core 0.3 from `0.2.0`. | [Overview](/integrations/frameworks/langchain-js) · [Cloud](/integrations/frameworks/langchain-js/cloud) · [Local](/integrations/frameworks/langchain-js/local) |
| Langflow | Custom visual-flow components for explicit store, prompt-ready search context, read-only chat memory, and scoped deletion. | Cloud or Local | [Cloud](/integrations/frameworks/langflow/cloud) · [Local](/integrations/frameworks/langflow/local) |
| LangGraph (JS) | Retrieve and ingest node factories for durable memory inside state graphs. | Cloud or Local | [Cloud](/integrations/frameworks/langgraph-js/cloud) · [Local](/integrations/frameworks/langgraph-js/local) |
| Mastra | Memory search/ingest tools for Mastra agents. | Cloud or Local | [Cloud](/integrations/frameworks/mastra/cloud) · [Local](/integrations/frameworks/mastra/local) |

## Start with Hosted Cloud

Hosted Cloud is the default and fastest path. Complete the [Atomic Memory quickstart](/quickstart), then follow your host's guide to install its integration and connect the Cloud backend.

## Wire MCP manually

Run `am init` and select the Hosted Cloud project you want before creating the host key. You can also create the key directly on the project's [API Keys page](/cloud/how-to/api-keys). Each active key counts toward the [workspace limit](/cloud/how-to/api-keys#workspace-api-key-limits).

**Do not use `am integrate` on Hosted Cloud** in current CLI releases. It sets a namespace filter that ingest does not write, so recall can miss new facts, and it locks scope to the OS username with no working override. See [CLI → Agent host MCP](/cli#agent-host-mcp-manual-install).

The [host guides](#coding-agents) pin `@atomicmemory/mcp-server@0.1.6` for manual installs. Save `ATOMICMEMORY_API_URL=https://api.atomicstrata.ai`, your unique `ATOMICMEMORY_SCOPE_USER` and `ATOMICMEMORY_SCOPE_LOCK=true` in your personal server configuration. Supply only the matching key at launch. The lock restricts tool calls on that server. Anyone with a project key can query other user IDs in the project. Use separate projects for privacy.

The [Claude Code plugin](/integrations/coding-agents/claude-code/cloud#plugin-with-automatic-capture) manages its own server and requires a dedicated single-person Cloud project and key.

Prefer to run Core on your machine? Complete the [Connected Local quickstart](/open-source/quickstart), then choose the Local guide for your host. The same memory tools work with either deployment.

Your host

Coding agentsClaude Code · Codex · Cursor · OpenCode · Gemini CLI · Grok Build

FrameworksVercel AI · LangChain · LangGraph · Langflow · Mastra

MCP tools / SDK adapters

Shared surface

MCP server

SDK adapters

Backend

Atomic Memoryhosted or self-hosted

### Verify the Cloud user

Use a disposable project and test identity so the synthetic preference won't affect later sessions. Use a fresh code for each host and run. After the host saves and recalls a synthetic fact, open **Search** in the intended Cloud project's [Playground](/cloud/how-to/playground). Authenticate with a key for that project. Enter the exact user ID you configured, then repeat the query. Confirm the new code and preference appear together. A tool list or a successful host search alone cannot rule out local Core or a fallback OS username.

For a manual MCP setup with `ATOMICMEMORY_SCOPE_LOCK=true`, also test the lock in a disposable project. Call `memory_search` with `{"query":"seat","scope":{"user":"different-test-user"}}`, using a test ID different from the configured one. Inspect the actual tool arguments and expect `scope is locked`. An empty search result or a client that silently omits the override does not verify the lock. This checks MCP, not hooks.

These checks cover only that configuration. When switching to the intended project and user, replace the test credentials and restart the host. Repeat the identity check with a harmless fact you want to keep and, for locked setups, repeat the lock check with a second test ID you control before sending sensitive data.

## Shared memory surface

Most coding-agent integrations use the shared MCP server from the [`packages/mcp-server`](https://github.com/atomicstrata/atomicmemory/tree/main/packages/mcp-server) package in the public [`atomicstrata/atomicmemory`](https://github.com/atomicstrata/atomicmemory) monorepo:

| Tool | Purpose |
| --- | --- |
| `memory_search` | Search durable memory by meaning. |
| `memory_ingest` | Store durable facts, decisions, preferences, or exact session snapshots. |
| `memory_package` | Build a token-budgeted context package. |
| `memory_list` | Inspect recent scoped memories. |

### Verbatim ingest and contentClass

Core 1.2.0+ with default `RAW_CONTENT_POLICY=reject` refuses unstamped verbatim content and also rejects `contentClass: "raw"`. For `mode: "verbatim"` on default-policy deployments, pass `contentClass: "summary"` or `"redacted"` — distil handoff snapshots rather than sending raw transcripts.

The `"raw"` enum value is accepted only on deployments configured with `RAW_CONTENT_POLICY=allow`.

`contentClass` and `metadata` apply only to `mode: "verbatim"`. Put lineage in `provenance` (`source`, `sourceUrl`, `sourceId`). Reserve `metadata` for integration keys such as `externalId` and `dedupe_key` — reserved keys are rejected by MCP server 0.1.5+.

```json
{
  "mode": "verbatim",
  "content": "Distilled session summary, not a raw transcript.",
  "contentClass": "summary",
  "provenance": { "source": "cursor", "sourceUrl": "cursor://session/<id>" },
  "metadata": { "dedupe_key": "<stable-id>" },
  "scope": { "user": "<user>" }
}
```

See [Using the Open Source backend](/sdk/guides/atomicmemory-backend) for SDK details and `RAW_CONTENT_POLICY`.

Framework integrations use the TypeScript or Python SDK directly. Choose model-selected tools or application-owned retrieval and ingest. Supported scope fields and isolation depend on the provider. See [Scopes and identity](/sdk/concepts/scopes-and-identity).

Terminal users: run `am init` for [Hosted Cloud](/quickstart), or `am init --local` for [Connected Local](/open-source/quickstart). See the [CLI](/cli) for memory commands, migration, and diagnostics.

## Run Core with local embeddings

For Cursor, Hermes or OpenClaw, this container uses OpenAI for extraction and local `transformers` embeddings. If you already have Core running from `am init --local`, use that instance instead or stop it before reusing the same port.

Check `docker ps -a` and the data directory before starting Core. Removing `atomicmemory-core` leaves its database on disk. Use the fresh-install command below or in the Codex or Claude Code guide only if the container is absent and `$HOME/.atomicstrata/atomicmemory-docker` is new or empty. If data remains without a container, stop. Back it up and recover the original image, embedding settings and credentials from your deployment records before following the replacement guidance below. For a separate installation, choose a new empty directory instead.

Before reusing `atomicmemory-core`, check the image, network, providers, embedding settings and data mount. These commands omit API keys:

```bash
docker inspect --format '{{.Image}} {{.HostConfig.NetworkMode}} publish-all={{.HostConfig.PublishAllPorts}} {{json .HostConfig.PortBindings}}' atomicmemory-core
docker inspect --format '{{range .Config.Env}}{{println .}}{{end}}' atomicmemory-core |
  grep -E '^(LLM_PROVIDER|EMBEDDING_PROVIDER|EMBEDDING_MODEL|EMBEDDING_DIMENSIONS|CODEX_AUTH_PATH)='
docker inspect --format '{{range .Mounts}}{{println .Type .Name .Source "->" .Destination "writable:" .RW}}{{end}}' atomicmemory-core
```

For this setup, require bridge networking (`bridge`, or `default` for the default bridge on older engines), `publish-all=false` and a single `17350/tcp` binding with `HostIp` `127.0.0.1` and `HostPort` `17350`. If the container exposes Core beyond loopback, stop it with `docker stop atomicmemory-core` and use the replacement steps below before running it again. Confirm the embedding model and dimensions from the original deployment if the image uses defaults. If you cannot confirm them, stop before reusing the database.

These commands do not verify credentials. If a key or auth file may have changed, follow the replacement steps below. Otherwise, if the settings match, reuse the running container or run `docker start atomicmemory-core` if stopped. A restart keeps the old environment. To correct the binding or change extraction providers or keys:

1.  Stop the container with `docker stop atomicmemory-core`. Make a separate backup of the Postgres data before starting a new image. Renaming the container does **not** back up the database.
2.  Free the name with `docker rename atomicmemory-core "atomicmemory-core-$(date +%s)"`.
3.  Adapt the fresh-install command below for OpenAI extraction, or the Codex or Claude Code command for account auth, **before running it**:
    -   Replace the entire image reference with the bare local `sha256:…` ID from the first command and use `--pull never` instead of `--pull always`.
    -   In `-v`, replace the part before `:/var/lib/atomicmemory/postgres` with the original bind path or named volume's **name**, not its internal Docker path. Never run two containers against the same data directory.
    -   Set `EMBEDDING_PROVIDER` and `EMBEDDING_DIMENSIONS` to their original values. Carry over any explicit `-e EMBEDDING_MODEL=...`. Supply current provider credentials from your secret manager, using the new key when rotating. Keep `-p 127.0.0.1:17350:17350` without `-P`.
    -   If the original deployment used a custom `CORE_API_KEY`, export that key from your secret manager and include `-e CORE_API_KEY` in the replacement command. Confirm it is set before starting the container. The extraction provider key does not authenticate Core clients.
4.  After verifying the new instance, remove the old stopped container by its renamed ID or name. Its configuration can still contain the old key.

The following setup is for OpenAI extraction only. For Codex or Claude Code account auth, return to the corresponding integration guide.

In a separate terminal, have your secret manager export `OPENAI_API_KEY` or use this hidden Bash or zsh prompt:

```bash
printf 'OpenAI key: '; IFS= read -rs OPENAI_API_KEY && export OPENAI_API_KEY
```

Run Docker in that shell. Plain `sudo` can drop the key. If you need elevated access and your policy permits it, replace `docker` with `sudo --preserve-env=OPENAI_API_KEY docker`. For a replacement that also uses a custom Core key, use `sudo --preserve-env=OPENAI_API_KEY,CORE_API_KEY docker` with both variables exported and both `-e` options. Stop if your policy blocks either variable.

```bash
: "${OPENAI_API_KEY:?Set OPENAI_API_KEY first}" && docker run -d --pull always \
  --name atomicmemory-core \
  -p 127.0.0.1:17350:17350 \
  -e LLM_PROVIDER=openai \
  -e OPENAI_API_KEY \
  -e EMBEDDING_PROVIDER=transformers \
  -e EMBEDDING_DIMENSIONS=384 \
  -v "$HOME/.atomicstrata/atomicmemory-docker:/var/lib/atomicmemory/postgres" \
  ghcr.io/atomicstrata/atomicmemory-core:latest
```

Return to your host setup in a shell without the OpenAI key. The server listens at `http://127.0.0.1:17350`.

## LLMWiki import availability

Guarded LLMWiki import is a direct Core preview. Compatible Core, `@atomicmemory/sdk`, and `@atomicmemory/cli` releases are pending. The guarded import is not available on Hosted Cloud.

The published `@atomicmemory/llmwiki` bridge produces unclassified verbatim inputs. Hosted Cloud rejects those writes, including imports made with `atomicmemory import --type llmwiki` in the published legacy npm CLI.

## Backend choice

Integrations are backend-agnostic. The SDK's [`MemoryProvider` model](/sdk/concepts/provider-model) lets the same integration point at self-hosted `atomicmemory-core` or another registered provider by configuration.

## Contributing

Source lives in the public [`atomicstrata/atomicmemory`](https://github.com/atomicstrata/atomicmemory) monorepo:

-   MCP server: [`packages/mcp-server`](https://github.com/atomicstrata/atomicmemory/tree/main/packages/mcp-server)
-   Framework adapters: [`adapters/*`](https://github.com/atomicstrata/atomicmemory/tree/main/adapters)
-   Host plugins: [`plugins/*`](https://github.com/atomicstrata/atomicmemory/tree/main/plugins)
