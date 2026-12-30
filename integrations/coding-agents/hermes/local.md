# Hermes Local

Give Hermes Agent persistent, cross-session memory backed by Open Source. Unlike MCP-backed coding-agent plugins, Hermes uses a native Python memory provider that participates directly in prefetch, turn sync, and shutdown hooks. The published npm installer copies the provider into your Hermes profile; the provider then uses the published Atomic Memory Python SDK from the Hermes Python environment.

This page covers the Connected Local option. For managed memory without Docker or a model-provider key, start with [Hermes Cloud](/integrations/coding-agents/hermes/cloud).

Already ran am init --local?

Skip step 1 and use your instance token in step 3. The default `am init --local` setup uses OpenAI for both extraction and embeddings. Follow step 1 instead if you want local `transformers` embeddings.

## Quick start

### 1. Start Core

[Run Core with local embeddings](/integrations/overview#run-core-with-local-embeddings), then return here to connect Hermes.

### 2. Install the provider

Before upgrading to 0.2.3, set `ATOMICMEMORY_API_URL` to your Core URL in every Hermes launcher and gateway service. A key without a URL selects Hosted Cloud and can send your Core token there.

You need Node.js 22 or newer for the installer. Use the Python 3.10+ environment that runs Hermes:

```bash
unset ATOMICMEMORY_API_KEY
python -m pip install "atomicmemory>=1.1.2,<2"
npx -y @atomicmemory/hermes-plugin@0.2.3 install
```

By default, the installer writes to `$HERMES_HOME/plugins/atomicmemory`. When `HERMES_HOME` is unset, it uses `$HOME/.hermes/plugins/atomicmemory`.

### 3. Configure the backend

Remove old Cloud settings from the active Hermes profile's `.env`. In each launch shell, clear any inherited key before selecting Core:

```bash
unset ATOMICMEMORY_API_KEY
export ATOMICMEMORY_API_URL="http://127.0.0.1:17350"
```

The Docker quickstart uses `local-dev-key` automatically. For `am init --local`, get `CORE_API_KEY` from `am instance status --show-secrets` in a private terminal. Have your secret manager supply it as `ATOMICMEMORY_API_KEY` to Hermes, or use the [hidden prompt](/cli#load-a-host-key-in-bash-or-zsh) after setting the URL.

For a gateway, remove stale Cloud credentials from the service environment, set the Core URL and supply a custom token only if needed. Restart the service; shell changes do not update a running gateway.

### 4. Select the provider

```bash
hermes memory setup
hermes memory status
```

## Features

-   **Native provider lifecycle.** Hermes calls the Open Source provider during recall, ingest, and shutdown.
-   **Background recall.** Prefetch prepares memory for the next turn without blocking the chat loop.
-   **Non-blocking ingest.** Completed turns sync in the background.
-   **Shared or siloed memory.** Hermes can recall all user memories or only Hermes-ingested memories.
-   **Explicit tools.** Agents can search, package context, store conclusions, and inspect recent records.
-   **SDK-backed provider.** Hermes-specific code owns registration and hooks; memory semantics flow through the published Python SDK.

## Modes of operation

| Mode | Recall and sync | Explicit tools |
| --- | --- | --- |
| `hybrid` | Yes | Yes |
| `context` | Yes | Hidden |
| `tools` | Disabled | Yes |

| Scope | Recall |
| --- | --- |
| `shared` | All Open Source memories for the user. |
| `siloed` | Only Hermes-ingested memories. |

## Configuration

For a remote Open Source service, set `ATOMICMEMORY_API_URL` to its trusted HTTPS endpoint instead of loopback. Load its issued key as in [step 3](#3-configure-the-backend).

Hermes' setup wizard prompts for:

| Field | Purpose |
| --- | --- |
| `scope_user` | User identity used for Open Source scope. |
| `memory_scope` | `shared` or `siloed`. |

Connection settings:

| Env var | Purpose |
| --- | --- |
| `ATOMICMEMORY_API_URL` | Set the Core URL explicitly for Connected Local, even if it is the default loopback address. In 0.2.3, a key without a URL selects Hosted Cloud. |
| `ATOMICMEMORY_API_KEY` | Leave unset for the Docker quickstart. Otherwise supply your Core token. |

Optional environment:

| Env var | Purpose |
| --- | --- |
| `ATOMICMEMORY_PROVIDER` | SDK provider name. Defaults to `atomicmemory`. |
| `ATOMICMEMORY_SCOPE_USER` | Fallback when neither the host nor the saved configuration supplies a user. |
| `ATOMICMEMORY_MEMORY_SCOPE` | `shared` or `siloed`. Defaults to `shared`. |
| `ATOMICMEMORY_MEMORY_MODE` | `hybrid`, `context`, or `tools`. Defaults to `hybrid`. |
| `ATOMICMEMORY_PREFETCH_ENABLED` | `true` or `false`. Defaults to `true`. |
| `ATOMICMEMORY_PREFETCH_METHOD` | `context` or `fast`. Defaults to `context`. |

Advanced settings live in `$HERMES_HOME/atomicmemory.json`:

| Key | Purpose |
| --- | --- |
| `memory_mode` | `hybrid`, `context`, or `tools`. |
| `prefetch_enabled` | Enable background recall. |
| `prefetch_method` | `context` for packages or `fast` for lower-latency search. |
| `search_limit` | Default search/list limit. |
| `token_budget` | Default context-package token budget. |

Secrets stay in the environment, not in the Hermes config file.

The host's `user_id` overrides saved `scope_user`, which overrides `ATOMICMEMORY_SCOPE_USER`. Remove `scope_user` from the profile's JSON to use the environment fallback, then restart Hermes. For example, set the fallback before starting a new session:

```bash
export ATOMICMEMORY_SCOPE_USER="you@company.com"
```

For local provider development, install from a checkout instead:

```bash
git clone https://github.com/atomicstrata/atomicmemory.git
cd atomicmemory

hermes_home="${HERMES_HOME:-$HOME/.hermes}"
mkdir -p "$hermes_home/plugins"
ln -s "$(pwd)/plugins/hermes" "$hermes_home/plugins/atomicmemory"
```

If `plugins/atomicmemory` already exists there, move it aside before running `ln`. Otherwise the link is created inside the old directory.

The published npm package is the supported distribution path for the provider itself. Its `plugin.yaml` declares the Python SDK dependency that Hermes should install into its own Python environment.

## Tools

| Tool | Maps to | Purpose |
| --- | --- | --- |
| `atomicmemory_search` | `MemoryClient.search` | Search Open Source by meaning. |
| `atomicmemory_context` | `MemoryClient.package` | Build an injection-ready context package. |
| `atomicmemory_conclude` | `MemoryClient.ingest` | Store one explicit durable fact verbatim. **Requires** `content_class` (`summary` or `redacted` on default-policy Core; `raw` only when `RAW_CONTENT_POLICY=allow`) on plugin **0.2.0+**. |
| `atomicmemory_profile` | `MemoryClient.list` | List recent records for the current user. |

Example:

```python
atomicmemory_conclude(
    conclusion="User prefers terse answers.",
    content_class="summary",
)
```

See [Integrations overview](/integrations/overview#verbatim-ingest-and-contentclass).

## Lifecycle hooks

| Hook | What it does |
| --- | --- |
| `queue_prefetch(query)` | Starts background recall for the next turn. |
| `prefetch(query)` | Returns the most recent completed recall and clears the slot. |
| `sync_turn(user, assistant)` | Enqueues a completed turn for non-blocking ingest. |
| `on_session_end(messages)` | Drains the worker and closes the SDK client. |
| `shutdown` | Releases provider resources when Hermes exits. |

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| Provider does not appear | Confirm the provider is installed under `$HERMES_HOME/plugins/atomicmemory`, or under `$HOME/.hermes/plugins/atomicmemory` when `HERMES_HOME` is unset. |
| Provider unavailable | Confirm `ATOMICMEMORY_API_URL`, `ATOMICMEMORY_API_KEY`, and that Hermes installed the `atomicmemory` Python SDK dependency from `plugin.yaml`. |
| Local calls reach Cloud after an upgrade | Stop Hermes and the gateway, restore the Core URL and rotate any Core token sent to Cloud before restarting. |
| Siloed recall fails | Use `ATOMICMEMORY_PROVIDER=atomicmemory` or switch to `shared`. |
| Calls pause after repeated backend failures | Hermes opens a circuit breaker after five SDK failures and resumes after roughly two minutes. Check the Open Source service before retrying. |

## Update

After changing the Hermes provider, restart Hermes so it reloads the plugin. For published installs, set the Core URL as in [step 2](#2-install-the-provider), then run `npx -y @atomicmemory/hermes-plugin@0.2.3 install`. For source installs, update the monorepo checkout and refresh the symlink before restarting.

## Development

For source builds, plugin development, and local adapter testing, see the [integration contributor notes](/integrations/overview#contributing).

## See also

-   [Integrations overview](/integrations/overview)
-   [SDK provider model](/sdk/concepts/provider-model)
-   [Scopes and identity](/sdk/concepts/scopes-and-identity)
