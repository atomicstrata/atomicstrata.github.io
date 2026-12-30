# Environment variables

**For a new Cloud setup, leave the defaults alone.** [Run `am init`](/cli) to sign in. The CLI saves its own credential. For [stdio MCP](/integrations/mcp) or the [Node SDK](/sdk/quickstart), supply a dedicated project key through your secret manager as `ATOMICMEMORY_API_KEY`.

| Client | How it selects the backend |
| --- | --- |
| `am` 0.5.0 | A fresh profile uses `https://api.atomicstrata.ai`. Subsequent commands use the selected profile unless overridden. |
| MCP 0.1.6 (stdio) | With a key, defaults to Cloud. With neither a key nor a URL, tries Core at `http://127.0.0.1:17350`. Check the key is available before writing. |
| Node SDK 1.1.2 | `new MemoryClient()` reads the Cloud key. For a different endpoint pass `providers.atomicmemory.apiUrl` in code. It does **not** read `ATOMICMEMORY_API_URL` automatically. |
| [Python SDK](/sdk/python) 1.1.4 | Pass `api_url` and `api_key` in the provider configuration. Read the secret in your application. |

## Switch back to Cloud

Skip this section on a fresh install. If you've used another backend, quit the agent and remove old overrides from its server entry, hooks, `.env` files and launcher. Shell changes alone won't update an IDE or service. In Bash or zsh, clear previous settings for this session:

```bash
unset ATOMICMEMORY_API_URL ATOMICMEMORY_API_KEY ATOMICMEMORY_API_KEY_FORCE
unset ATOMICMEMORY_PROFILE ATOMICMEMORY_ENV ATOMICMEMORY_PROVIDER
unset ATOMICMEMORY_OAUTH_ISSUER ATOMICMEMORY_OAUTH_CLIENT_ID
unset ATOMICMEMORY_SCOPE_USER ATOMICMEMORY_SCOPE_AGENT ATOMICMEMORY_SCOPE_THREAD
unset ATOMICMEMORY_SCOPE_NAMESPACE ATOMICMEMORY_SCOPE_WORKSPACE ATOMICMEMORY_SCOPE_AGENT_ID
```

If you already have `am`, run `am config profile list`. [Select the Cloud profile](/cloud/faq/switch-cli-profiles) or run `am init` to create one. Confirm the saved project with `am config profile show` and the effective Cloud URL with `am config env show`. A profile name missing from the list can resolve to Cloud defaults. Use an exact name from the list. Restore your agent's intended user ID and scope lock, then supply the matching Cloud key and restart the agent.

## Change the endpoint

For [Connected Local](/open-source/quickstart), use `am init --local`. The agent runs separately. **Set the Core URL in the MCP server entry before supplying the Core token** or the server can send it to Cloud. For example, in a dedicated launcher for local stdio MCP:

```bash
export ATOMICMEMORY_API_URL=http://127.0.0.1:17350
export ATOMICMEMORY_API_KEY="${CORE_API_KEY:?Load your Core token first}"
```

Keep this pair out of your global shell profile. Use a trusted HTTPS URL for a remote server. Never paste keys into chat or commit them to a repository.

| Variable | Effect |
| --- | --- |
| `ATOMICMEMORY_API_URL` | Overrides the CLI base URL (`--base-url`), MCP endpoint or supported plugin endpoint. The Mem0 migration script also reads it. |
| `ATOMICMEMORY_API_KEY` | Cloud project key. An init-managed CLI profile prefers its matching saved key but can fall back to this variable. For Local MCP, pair a Core token with the explicit Core URL. |
| `ATOMICMEMORY_API_KEY_FORCE` | `1` lets an environment key override an `am init` managed Cloud credential. Leave unset otherwise. |
| `ATOMICMEMORY_PROFILE` | Selects a saved CLI profile (`--profile`) for this process. |
| `ATOMICMEMORY_ENV` | CLI environment preset (`--environment`); the public binary supports `prod`. |
| `ATOMICMEMORY_OAUTH_ISSUER`, `ATOMICMEMORY_OAUTH_CLIENT_ID` | OAuth issuer and client ID for a custom Cloud deployment. |
| `ATOMICMEMORY_PROVIDER` | MCP provider. Defaults to `atomicmemory`; `mem0` requires an explicit URL. |

## Identity and scope

Use the same stable user ID in each client. A project key can access other users in that project. Keep unrelated tenants in separate projects.

| Variable | Effect |
| --- | --- |
| `ATOMICMEMORY_SCOPE_USER` | CLI `--scope-user` and MCP user. Cloud CLI falls back to `default`; stdio MCP can infer the OS user from `USER` or `USERNAME`. Set it explicitly for shared recall. |
| `ATOMICMEMORY_SCOPE_LOCK` | MCP defaults to unlocked. Set `true` to prevent tool calls from switching users. Does not restrict plugin hooks. |
| `ATOMICMEMORY_SCOPE_THREAD` | CLI `--scope-thread` or MCP session scope. Leave unset on Cloud v1. An explicit thread [replaces the user as the memory subject](/sdk/concepts/scopes-and-identity#atomicmemory-provider-boundaries). |
| `ATOMICMEMORY_SCOPE_NAMESPACE` | MCP namespace or CLI `--scope-namespace` for search and package. Omit on Cloud so writes and reads match. |
| `ATOMICMEMORY_SCOPE_AGENT` | MCP or plugin agent identity. SDK 1.1.2 omits it on generic AtomicMemory ingest and search. It cannot isolate those operations. |
| `ATOMICMEMORY_SCOPE_AGENT_ID`, `ATOMICMEMORY_SCOPE_WORKSPACE` | CLI Core workspace pair (`--scope-agent-id`, `--scope-workspace`). The agent ID must be a UUID. |

## CLI and local instances

| Variable | Effect |
| --- | --- |
| `ATOMICMEMORY_CORE_API_KEY`, `CORE_API_KEY` | Local Core token override for supported CLI operations. The prefixed name takes precedence. |
| `ATOMICMEMORY_CORE_IMAGE` | Core Docker image override. |
| `OPENAI_API_KEY` | Model credential for local configurations using OpenAI. Cloud memory does not need it. |
| `AM_SLM_MANIFEST_URL` | Overrides the local model manifest location. Use only a trusted source. |
| `AM_VERIFY_ATTESTATION` | `1` requests release attestation verification during installation or update. |
| `AM_TELEMETRY` | `0`, `false` or `off` disables CLI activation telemetry. |
| `AM_POSTHOG_HOST`, `AM_POSTHOG_KEY` | Custom telemetry destination and project token. Fallbacks: `NEXT_PUBLIC_POSTHOG_HOST`, `NEXT_PUBLIC_POSTHOG_KEY`. |
| `RUST_LOG` | CLI log filter. Review debug output for secrets before sharing. |
| `XDG_CONFIG_HOME` | Configuration root on systems that use XDG directories. |

For the self-hosted server's database, storage, model and embedding settings, see the [Core environment example](https://github.com/atomicstrata/atomicmemory/blob/cli-v0.5.0/packages/core/.env.example). These are server settings, separate from your agent's environment.

| Other names in the guides | Where they apply |
| --- | --- |
| `CORE_API_URL`, `CORE_URL` | Application variables in Local examples. Pass the value to the SDK as `apiUrl`. |
| `CORE_ADMIN_API_KEY`, `CORE_TEST_SCOPE_ALLOW_PATTERN` | Server-only controls for cleanup of test scopes. Never supply the admin key to an agent. |
| `CORE_RUNTIME_CONFIG_MUTATION_ENABLED` | Enables runtime configuration changes for development or tests. Leave off in production. |
| `AM_API_URL`, `AM_CORE_API_KEY` | [Managed infrastructure settings](/cloud/authentication). Cloud operators supply these. |

## MCP HTTP server

Coding agents in the [MCP guide](/integrations/mcp) use stdio. The following settings are for operators running the HTTP transport. HTTP requires `ATOMICMEMORY_API_URL` and authenticates requests individually. Bind to loopback for private testing; the default listener accepts all interfaces.

| Variable | Default and purpose |
| --- | --- |
| `ATOMICMEMORY_MCP_TRANSPORT` | `stdio`; select `http` for Streamable HTTP. |
| `ATOMICMEMORY_MCP_HOST`, `ATOMICMEMORY_MCP_PORT` | `0.0.0.0` and `3100`. |
| `ATOMICMEMORY_MCP_ALLOWED_HOSTS` | Comma-separated allowed hostnames. |
| `ATOMICMEMORY_MCP_ENABLE_SSE` | `true`; set `false` to disable server-sent events. |
| `ATOMICMEMORY_MCP_SESSION_IDLE_TTL_MS` | `1800000` (30 minutes) until idle sessions expire. |
| `ATOMICMEMORY_MCP_MAX_SESSIONS`, `ATOMICMEMORY_MCP_MAX_SESSIONS_PER_KEY` | `1000` total and `50` per key. |
| `ATOMICMEMORY_MCP_AUTH_TIMEOUT_MS`, `ATOMICMEMORY_MCP_AUTH_CACHE_TTL_MS` | `5000` for authentication and `60000` for cached results. |

## Plugins and frameworks

### Claude Code hooks

Review [what the plugin captures](/integrations/coding-agents/claude-code/cloud#plugin-with-automatic-capture) before enabling it. These settings apply to the 0.2.3 hooks.

| Variable | Default and purpose |
| --- | --- |
| `ATOMICMEMORY_CAPTURE_LEVEL` | `balanced`; `minimal` skips Stop capture. |
| `ATOMICMEMORY_PROMPT_SEARCH_ENABLED`, `ATOMICMEMORY_SEMANTIC_PROMPTS_ENABLED` | Both `true`. Control prompt retrieval and semantic prompt capture. |
| `ATOMICMEMORY_PROMPT_SEARCH_MIN_CHARS`, `ATOMICMEMORY_PROMPT_SEARCH_LIMIT` | Search from `20` characters, up to `5` results. |
| `ATOMICMEMORY_PROMPT_CONTEXT_PER_HIT_CHARS`, `ATOMICMEMORY_PROMPT_CONTEXT_TOTAL_CHARS` | `800` characters per hit and `4000` total. |
| `ATOMICMEMORY_STOP_MIN_ASSISTANT_CHARS`, `ATOMICMEMORY_STOP_MAX_SUMMARY_CHARS` | Minimum response length `200`; summary limit `600` characters. |
| `ATOMICMEMORY_COMPACT_MAX_SUMMARY_CHARS` | Compaction summary limit `2400` characters. |
| `ATOMICMEMORY_TASK_MIN_TOOL_CALLS`, `ATOMICMEMORY_TASK_MAX_DESCRIPTION_CHARS` | Task threshold `5` calls and description limit `600` characters. |
| `ATOMICMEMORY_SEARCH_TIMEOUT_SECONDS`, `ATOMICMEMORY_WRITE_TIMEOUT_SECONDS` | `3` for searches and `8` for writes. |
| `ATOMICMEMORY_DEBUG` | `1` enables hook diagnostics. |

### Hermes and Langflow

| Variable | Effect |
| --- | --- |
| `ATOMICMEMORY_MEMORY_MODE` | [Hermes](/integrations/coding-agents/hermes/cloud) defaults to `hybrid`. Choose `tools` for explicit calls or `context` for contextual memory. |
| `ATOMICMEMORY_MEMORY_SCOPE` | `shared` by default; `siloed` separates contexts. |
| `ATOMICMEMORY_PREFETCH_ENABLED`, `ATOMICMEMORY_PREFETCH_METHOD` | Prefetch defaults to `true` with `context` retrieval. `fast` is also available. |
| `ATOMICMEMORY_SEARCH_LIMIT`, `ATOMICMEMORY_TOKEN_BUDGET` | Hermes defaults to `5` hits and `4000` tokens. |
| `ATOMICMEMORY_LANGFLOW_ALLOWED_HOSTS`, `ATOMICMEMORY_LANGFLOW_ALLOW_REMOTE` | [Langflow](/integrations/frameworks/langflow/cloud) blocks remote connections by default. Allow only the intended hostname and leave the broad override unset. |
