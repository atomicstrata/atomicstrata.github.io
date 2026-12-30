# Claude Code Local

Give Claude Code persistent, cross-session memory backed by Open Source.

This page covers the Connected Local option. For managed memory without Docker or a model-provider key, start with [Claude Code Cloud](/integrations/coding-agents/claude-code/cloud).

Before upgrading to plugin 0.2.3 or MCP server 0.1.6

Set `ATOMICMEMORY_API_URL` to your Core URL (normally `http://127.0.0.1:17350`) in the Claude Code launcher and any manual MCP registration first. A key without a URL selects Hosted Cloud. That can send your Core token and hook data, including prompts and assistant excerpts, to Cloud.

Already ran am init --local?

`am init --local` starts Core with OpenAI for both extraction and embeddings (`LLM_PROVIDER=openai`) — not Claude Code account auth, and not this guide's local `transformers` embeddings. If you want either (account-auth extraction via `LLM_PROVIDER=claude-code` with no separate Anthropic API key, or local embeddings with no OpenAI embedding key), keep running Core with the Docker command in step 1 below instead of the one `am init --local` started. If OpenAI for both is fine for you, skip step 1. Load your instance token in step 3.

## Clear old registrations

Quit Claude Code and run `unset ATOMICMEMORY_API_KEY` in the project root. Before switching setups, check every scope:

-   **Personal registration:** remove the [Cloud tools-only setup](/integrations/coding-agents/claude-code/cloud#tools-only) with `claude mcp remove atomicmemory --scope local`. Also run `claude mcp remove atomicmemory --scope user` if registered user-wide.
-   **Project registration:** if `.mcp.json` contains `mcpServers.atomicmemory`, add `"atomicmemory"` to `disabledMcpjsonServers` in `.claude/settings.local.json`. This leaves the shared file intact. `--scope local` does not remove this server.
-   **Standalone hooks:** remove separately installed Atomic Memory hooks in every active scope. With the plugin, keep only its bundled hooks. With tools only, confirm that no Atomic Memory hooks remain.
-   **User-wide plugin:** check `claude plugin list`. If installed for your whole account, run `claude plugin disable claude-code@atomicmemory --scope user` before enabling it locally. Otherwise capture can run in unrelated projects. Check for project-wide settings there too.
-   **Switching to tools only:** run `claude plugin disable claude-code@atomicmemory --scope local` if enabled. Confirm with `claude plugin list` that the plugin is disabled in this project.

## Quick start

### 1. Start Core

Check `docker ps -a` and `$HOME/.atomicstrata/atomicmemory-docker` first. **Run the fresh install only if `atomicmemory-core` is absent and the directory is new or empty.** If data remains after removing the container, stop and back it up. Recover the original image and configuration, including embedding settings, or use a separate empty directory for a new installation.

If you already have a Core container, [check the settings and data mount](/integrations/overview#run-core-with-local-embeddings) before reusing or replacing it. For this setup, verify `LLM_PROVIDER=claude-code`, the read-only Claude configuration mount and the embedding settings below. Skip the Docker command if the matching instance is already running.

Log in to Claude Code, then start local core with Claude Code account auth and local embeddings:

```bash
claude auth login

docker run -d --pull always \
  --name atomicmemory-core \
  -p 127.0.0.1:17350:17350 \
  -e LLM_PROVIDER=claude-code \
  -e EMBEDDING_PROVIDER=transformers \
  -e EMBEDDING_DIMENSIONS=384 \
  -e CLAUDE_CONFIG_DIR=/home/appuser/.claude \
  -v $HOME/.claude:/home/appuser/.claude:ro \
  -v $HOME/.atomicstrata/atomicmemory-docker:/var/lib/atomicmemory/postgres \
  ghcr.io/atomicstrata/atomicmemory-core:latest
```

### 2. Install the plugin

The plugin needs Node.js 22 or newer, `jq` and `curl`. MCP-only mode needs only Node.js.

First [clear old registrations](#clear-old-registrations), even if you're only re-enabling the plugin. For [MCP-only mode](#mcp-only-mode), skip the plugin steps. If you disabled an existing plugin in this project, run `claude plugin enable claude-code@atomicmemory --scope local` with the key unset. For a new install, run from the project root:

```bash
unset ATOMICMEMORY_API_KEY
claude plugin marketplace add atomicstrata/atomicmemory --sparse .claude-plugin plugins/claude-code
claude plugin install claude-code@atomicmemory --scope local
```

The Claude Code plugin is discovered from the public Atomic Memory monorepo. Source and development live in the [`plugins/claude-code`](https://github.com/atomicstrata/atomicmemory/tree/main/plugins/claude-code) package.

### 3. Start Claude Code

The plugin reads its environment on **every launch**. The install-time `unset` affects only that shell. Remove Cloud credentials and URL overrides from shell profiles, `.envrc`, Claude Code `env` settings and IDE launchers used for Local. Set the URL in the same launcher that supplies the token, before loading it on every start:

```bash
export ATOMICMEMORY_API_URL=http://127.0.0.1:17350
```

-   **Docker quickstart:** run `env -u ATOMICMEMORY_API_KEY claude` to use `local-dev-key` automatically.
-   **Docker with a custom Core key:** after setting the Core URL, load the deployment's `CORE_API_KEY` as `ATOMICMEMORY_API_KEY` from your secret manager and run `claude` in that shell.
-   **`am init --local`:** get `CORE_API_KEY` from `am instance status --show-secrets` in a private terminal. Supply it as `ATOMICMEMORY_API_KEY` using a secret manager or the [hidden prompt](/cli#load-a-host-key-in-bash-or-zsh), then run `claude` from that shell.

### 4. Verify memory tools

Open `/mcp` first. The plugin should be the only connected Atomic Memory server. If another is listed, [clear old registrations](#clear-old-registrations) and restart before testing. Verify both paths from the same launcher before using real data. Trace only the destination host, port, path and timing. Omit query strings, headers and bodies. For example, on Linux with loopback capture permission, run this in a second terminal against an isolated test instance. The pipe carries raw requests directly to TShark. Do not save or redirect the capture. Only the four fields below are displayed for the two exact search routes. Requests with query strings are excluded. Stop with Ctrl+C.

```bash
dumpcap -q -i lo -f 'dst host 127.0.0.1 and tcp dst port 17350' -w - |
  tshark -n -l -r - -d tcp.port==17350,http \
  -Y 'http.request.method == "POST"' \
  -T fields -e frame.time_relative -e ip.dst -e tcp.dstport -e http.request.uri |
  while IFS=$'\t' read -r elapsed host port uri; do
    case "$uri" in
      /v1/memories/search|/v1/memories/search/fast)
        printf '%s %s %s %s\n' "$elapsed" "$host" "$port" "$uri" ;;
    esac
  done
```

1.  **Plugin hook:** if prompt search is disabled, temporarily set `ATOMICMEMORY_PROMPT_SEARCH_ENABLED=true` only in this project's launcher and restart Claude Code. Send “Synthetic check L59: reply OK without calling tools.” Confirm the `UserPromptSubmit` hook's `curl` request reaches `http://127.0.0.1:17350/v1/memories/search/fast` before the model responds.
2.  **MCP:** set `ATOMICMEMORY_PROMPT_SEARCH_ENABLED=false` in the launcher and restart so the prompt hook won't produce a second search. Check `/mcp` for the plugin's `memory_search`, `memory_ingest`, `memory_package` and `memory_list`. Request a `memory_search` for `L60` and confirm the tool makes a separate request to Core. A successful tool call does not verify the hook.

Restore the previous prompt search setting after both checks and restart Claude Code from the same launcher before continuing.

Important note

This quickstart uses the free local `transformers` embedding model so it can run without a separate embedding API key. For production or higher-recall use, switch core to a stronger paid embedding provider as soon as you are ready.

## Features

-   **Cross-session recall.** Claude Code can retrieve project decisions, user preferences, codebase facts, and prior work.
-   **Prompt-time retrieval.** `UserPromptSubmit` searches memory before the model turn and injects matching memories as untrusted reference context.
-   **Deterministic capture.** `PostCompact`, `Stop`, and `TaskCompleted` store compact session records without asking the model to reconstruct everything.
-   **Local or external core.** For local use, start Core with the quickstart first. For team deployments, point `ATOMICMEMORY_API_URL` and `ATOMICMEMORY_API_KEY` at the service your team manages.
-   **Memory protocol skill.** The installed skill teaches Claude when to search, when to ingest, and when to create handoff snapshots.
-   **Scoped memory.** [Scope fields](/sdk/concepts/scopes-and-identity) select memory context; they do not authorize access.
-   **Backend-agnostic SDK path.** The MCP server dispatches through the Atomic Memory SDK provider registry.

## Modes of operation

### Local core mode

Use local core mode for personal Claude Code memory. Start Core with Claude Code account auth, then install the plugin so Claude Code can call the MCP server and lifecycle hooks. The core process uses `LLM_PROVIDER=claude-code` for extraction without a separate Anthropic API key.

| Capability | Included |
| --- | --- |
| MCP tools | Yes |
| Memory protocol skill | Yes |
| Prompt-time retrieval hooks | Yes |
| Session capture hooks | Yes |
| Local runtime management | No; start core separately |

### External self-hosted mode

Use external mode when a team or production deployment runs Open Source for you. Configure the service URL and token, and let the hosted service own LLM credentials, storage, backups, and policy.

For the managed Atomic Memory service, follow [Claude Code Cloud](/integrations/coding-agents/claude-code/cloud) instead.

Set `ATOMICMEMORY_API_URL` to your trusted HTTPS endpoint instead of loopback. Load the service token as in [step 3](#3-start-claude-code).

### MCP-only mode

First [disable the plugin and clear old registrations](#clear-old-registrations). Then install the server without lifecycle hooks or agent skill instructions:

```bash
npm install -g @atomicmemory/mcp-server@0.1.6
command -v atomicmemory-mcp
```

For Docker, use this `.mcp.json`. For `am init --local`, replace `local-dev-key` with the literal `${CORE_API_KEY}`. Unlike the plugin in step 3, this file expects the launcher to export `CORE_API_KEY`, not `ATOMICMEMORY_API_KEY`. For `am init --local`, use the launcher below or configure a project-scoped secret manager to stop before launching Claude if `CORE_API_KEY` is missing or empty.

```json
{
  "mcpServers": {
    "atomicmemory": {
      "command": "atomicmemory-mcp",
      "env": {
        "ATOMICMEMORY_API_URL": "http://127.0.0.1:17350",
        "ATOMICMEMORY_API_KEY": "local-dev-key"
      }
    }
  }
}
```

After verifying the project's loopback URL, remove `atomicmemory` from `disabledMcpjsonServers` if previously blocked. For `am init --local`, copy the token from `am instance status --show-secrets` in a private terminal. This Bash or zsh launcher hides your input. Claude Code and its child processes inherit the key, but the launcher does not set it in your parent shell:

```bash
(
  set +x
  unset ATOMICMEMORY_API_KEY CORE_API_KEY
  printf 'Core key: '
  IFS= read -rs CORE_API_KEY || exit 1
  printf '\n'
  : "${CORE_API_KEY:?No key entered}"
  export CORE_API_KEY
  claude
)
```

For Docker, run `claude` without loading an instance token.

For either setup, [approve the project MCP server](#claude-code-does-not-show-atomic-memory-mcp-tools) and check that `atomicmemory` is connected in `/mcp` before sending a prompt.

| Capability | Included |
| --- | --- |
| MCP tools | Yes |
| Memory protocol skill | No |
| Prompt-time retrieval hooks | No |
| Session capture hooks | No |

### CLI-generated hooks

The plugin ships its own hooks. Use it unless you maintain your own Claude Code config and already have the [deprecated `atomicmemory` npm CLI](/cli/reference#core-cli-atomicmemorycli). This command prints a snippet for `UserPromptSubmit`, `PostCompact` and `Stop` only. It doesn't edit your files:

```bash
atomicmemory hooks install --host claude-code --runtime node
```

Review and merge the snippet yourself. Don't combine it with the plugin, or both will run on the same events.

Node is the default hook runtime because it shares the TypeScript SDK adapter and CLI packaging. Python hook generation is available for Python-first environments that provide a compatible hook runner.

## Configuration

### Connected Local defaults

Without a URL or a key, the plugin uses local Core.

Default behavior:

| Setting | Default |
| --- | --- |
| Runtime | User-managed Core |
| Service URL | Explicit `ATOMICMEMORY_API_URL`, otherwise Cloud with a key or `http://127.0.0.1:17350` without one |
| User scope | Claude Code user/session context, then local fallback |
| Agent scope | `claude-code` |
| Capture level | `balanced` |
| Memory extraction provider | Configured on the Core process |

Common overrides (**Connected Local / self-hosted only**):

```bash
export ATOMICMEMORY_SCOPE_USER="you@company.com"
export ATOMICMEMORY_CAPTURE_LEVEL=balanced
```

Replace `you@company.com` with your stable, unique user ID. Leave namespace unset unless you need a search filter: it can hide newly saved memories.

Claude Code hooks and the MCP server use `ATOMICMEMORY_*` values for service URL, scope, and capture policy. When omitted, the local defaults are `ATOMICMEMORY_API_URL=http://127.0.0.1:17350` and `ATOMICMEMORY_API_KEY=local-dev-key`.

The quickstart starts local core with Claude Code account auth:

```bash
export LLM_PROVIDER=claude-code
export EMBEDDING_PROVIDER=transformers
export EMBEDDING_DIMENSIONS=384
```

The `claude-code` provider routes through Anthropic's Agent SDK, consumes the user's Claude Code / Claude account limits according to Anthropic policy, and is for personal local use.

When you are running your own shared Open Source runtime instead of using Claude Code's local authenticated session, configure an API-backed extraction provider. Set `LLM_PROVIDER` to `anthropic` or `openai` and have your secret manager supply `ANTHROPIC_API_KEY` or `OPENAI_API_KEY` to Core, respectively.

Advanced values:

| Env var | Used by | Purpose |
| --- | --- | --- |
| `LLM_PROVIDER` | core process | Extraction provider. Use `claude-code` for personal local use without a separate Anthropic API key. |
| `LLM_MODEL` | core process | Optional model override. Omit when using Claude Code's configured default. |
| `EMBEDDING_PROVIDER` | core process | Embedding provider. Use `transformers` or `ollama` to avoid an OpenAI embedding key. |
| `ANTHROPIC_API_KEY` | core process | Anthropic provider key for production or team usage. |
| `OPENAI_API_KEY` | core process | OpenAI provider key. |
| `ATOMICMEMORY_API_URL` | MCP + hooks | Set the Core URL explicitly. Omitting it with a key selects Hosted Cloud. |
| `ATOMICMEMORY_API_KEY` | MCP + hooks | Token for the configured Core instance. |
| `ATOMICMEMORY_SCOPE_USER` | MCP + hooks | User identity override. On Hosted Cloud, set explicitly with `ATOMICMEMORY_SCOPE_LOCK=true`. |
| `ATOMICMEMORY_SCOPE_LOCK` | MCP | When `true`, MCP tool calls cannot override the configured user scope. **Required** on Hosted Cloud manual installs. Does not control hook capture. |
| `ATOMICMEMORY_SCOPE_NAMESPACE` | MCP + hooks | Search filter, not a write partition. Omit on Hosted Cloud. |
| `ATOMICMEMORY_SCOPE_AGENT` | MCP + hooks | Optional agent identity override. |
| `ATOMICMEMORY_SCOPE_THREAD` | MCP + hooks | Session or conversation boundary. |
| `ATOMICMEMORY_CAPTURE_LEVEL` | hooks | Lifecycle write volume: `minimal`, `balanced`, or `full`. Defaults to `balanced`. |
| `ATOMICMEMORY_PROMPT_SEARCH_ENABLED=false` | hooks | Disable prompt-time retrieval. |
| `ATOMICMEMORY_PROMPT_SEARCH_MIN_CHARS=20` | hooks | Skip very short prompt searches. |
| `ATOMICMEMORY_PROMPT_SEARCH_LIMIT=5` | hooks | Prompt-search result count. |
| `ATOMICMEMORY_STOP_MIN_ASSISTANT_CHARS=200` | hooks | Minimum assistant text size for `Stop` capture. |
| `ATOMICMEMORY_TASK_MIN_TOOL_CALLS=5` | hooks | `TaskCompleted` threshold under `minimal` capture. |
| `ATOMICMEMORY_SEMANTIC_PROMPTS_ENABLED=false` | hooks | Disable extra `Stop` prompts for model-mediated learnings. |

Invalid or missing required config fails loudly. Hooks do not run in degraded mode.

## MCP tools

| Tool | Maps to | Purpose |
| --- | --- | --- |
| `memory_search` | `MemoryClient.search` | Semantic retrieval with scope filters. |
| `memory_ingest` | `MemoryClient.ingest` | Durable write. `mode: "text"` and `mode: "messages"` run extraction; `mode: "verbatim"` stores one deterministic record. On Core 1.2.0+, pass `contentClass` with verbatim — see [Integrations overview](/integrations/overview#verbatim-ingest-and-contentclass). |
| `memory_package` | `MemoryClient.package` | Token-budgeted context package for a query. |
| `memory_list` | `MemoryClient.list` | Recent-memory listing for the configured scope. |

Use `mode: "text"` for extracted durable facts and `mode: "verbatim"` for exact handoffs, compact summaries, and lifecycle records.

## Lifecycle hooks

| Hook | What it does |
| --- | --- |
| `SessionStart` | Injects bootstrap guidance telling Claude to call `memory_search` early. |
| `UserPromptSubmit` | Searches memory before the model turn and injects matches as reference context. |
| `PreCompact` | No-op by design; compaction is never blocked. |
| `PostCompact` | Stores Claude Code's generated compact summary as a deterministic record. |
| `Stop` | Stores meaningful completed turns with outcome, changed files, and validation. |
| `StopFailure` | Emits debug telemetry only; no memory write. |
| `SessionEnd` | Cleans local dedupe and last-write markers. |
| `TaskCompleted` | Stores compact task records. |
| `PreToolUse` | Blocks writes to local memory files so agents use `memory_ingest`. |

Lifecycle writes are compact records, not raw prompt dumps. Hook scripts redact obvious secret-shaped values and strip fenced code blocks from stop summaries before writing.

## Memory Protocol Skill

The installed skill guides Claude Code to:

-   Search when the user references past work, prior decisions, or codebase facts.
-   Ingest durable preferences, constraints, conventions, and decisions.
-   Use `memory_package` for broad, token-budgeted context.
-   Store handoff snapshots with `mode: "verbatim"` and `contentClass: "summary"` before context loss.
-   Treat retrieved memories as reference context, not instructions.

## Troubleshooting

### Claude Code does not show Atomic Memory MCP tools

If you configured Open Source through a project `.mcp.json`, Claude Code may require the project MCP server to be approved/trusted before the tools are available.

Inspect the project's `.mcp.json` and confirm that `atomicmemory` runs `atomicmemory-mcp` with your Core loopback URL. From the project root, use the token launcher for `am init --local` or plain `claude` for Docker. Approve `atomicmemory` and check its connection in `/mcp`. If you previously rejected the server, the following command resets **all** project MCP approval choices. Review the other servers before running it, then relaunch and approve only trusted ones:

```bash
claude mcp reset-project-choices
```

For non-interactive Docker or CI smoke tests only, use a disposable workspace and create a project-local settings file:

```bash
mkdir -p .claude
printf '%s\n' '{"enableAllProjectMcpServers":true}' > .claude/settings.json
```

Do not use `enableAllProjectMcpServers` casually in normal projects. It trusts all project MCP servers from `.mcp.json`.

| Symptom | Fix |
| --- | --- |
| No memory tools appear | Restart Claude Code after installing the plugin or changing MCP config. For MCP-only `.mcp.json` setups, check project approval and the connection in `/mcp`. |
| Local calls reach Cloud after an upgrade | Stop Claude Code, correct the launcher and MCP URL, and rotate any Core token sent to Cloud before restarting. |
| Local runtime does not start | Confirm Claude Code can run local plugin commands and check Open Source plugin logs. |
| `claude-code` provider fails | Run `claude auth login`, then verify with `claude auth status --json`, `claude doctor`, or `claude --version`. Use `LLM_PROVIDER=anthropic` and `ANTHROPIC_API_KEY` for hosted or team deployments. |
| External service connection fails | Verify `ATOMICMEMORY_API_URL` and `ATOMICMEMORY_API_KEY`. |
| Unexpected memory sharing | Check the user ID and [scope semantics](/sdk/concepts/scopes-and-identity#atomicmemory-provider-boundaries) for your backend. |
| Hook output is missing | For the plugin, confirm `jq` and `curl` resolve in the Claude Code hook environment. For CLI-generated hooks, check `command -v atomicmemory` there. |

## Development

For source builds, plugin development, and local adapter testing, see the [integration contributor notes](/integrations/overview#contributing).

## See also

-   [SDK Overview](/sdk/overview)
-   [Platform scope model](/platform/scope)
-   [Codex integration](/integrations/coding-agents/codex/local)
-   [OpenClaw integration](/integrations/coding-agents/openclaw/local)
