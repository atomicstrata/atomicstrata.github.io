# Codex Cloud

Connect Codex on your computer to Atomic Memory Hosted Cloud. You can save a preference in one chat and recall it in the next. You don't need Docker or a model-provider key.

Already installed `atomicmemory-mcp` and saved a dedicated project key? Skip to [server setup](#3-register-the-mcp-server).

You need Node.js 22 or newer for the published MCP server.

## 1. Initialize Hosted Cloud

Choose a test project. If the Quickstart already selected it and `am` is available in this shell, continue to step 2.

```bash
unset ATOMICMEMORY_API_KEY
export ATOMICMEMORY_API_URL=https://api.atomicstrata.ai
curl --proto '=https' --tlsv1.2 -fsSL https://get.atomicstrata.ai/install.sh | sh -s -- --init
source "$HOME/.atomicmemory/env"
```

Plain `am init` signs you in, selects a Cloud project, and stores the CLI's project credential. See the [Quickstart](/quickstart) if you want to verify an ingest and search before connecting Codex.

## 2. Install the server and create a host credential

```bash
unset ATOMICMEMORY_API_KEY
export ATOMICMEMORY_API_URL=https://api.atomicstrata.ai
npm install -g @atomicmemory/mcp-server@0.1.6
command -v atomicmemory-mcp
am key create codex
```

Save the one-time secret in your secret manager.

## 3. Register the MCP server

Use this setup instead of [`am integrate` on Hosted Cloud](/cli#known-product-defects-am-integrate).

[Disable any Local Atomic Memory hooks](/integrations/coding-agents/codex/local#cli-generated-hooks) and remove stale Core credentials from shell and IDE launchers before supplying the Cloud key.

Edit your user-level Codex config (`~/.codex/config.toml` by default). If you previously ran `codex mcp add atomicmemory`, replace the existing `[mcp_servers.atomicmemory]` table and any `[mcp_servers.atomicmemory.env]` table with the following. Keep only one copy of each table. Revoke any old key stored inline after switching to the new credential. Replace `you@company.com` with your stable, unique user ID.

```toml
[mcp_servers.atomicmemory]
command = "atomicmemory-mcp"
env_vars = ["ATOMICMEMORY_API_KEY"]

[mcp_servers.atomicmemory.env]
ATOMICMEMORY_PROVIDER = "atomicmemory"
ATOMICMEMORY_API_URL = "https://api.atomicstrata.ai"
ATOMICMEMORY_SCOPE_USER = "you@company.com"
ATOMICMEMORY_SCOPE_LOCK = "true"
```

On every launch, supply `ATOMICMEMORY_API_KEY` through your secret manager or the [hidden prompt](/cli#load-a-host-key-in-bash-or-zsh). Only the key is forwarded. The server locks tool calls to the configured user. Keep `agent`, `thread` and `namespace` out of the Cloud scope.

## 4. Optional: add the memory protocol skill

MCP provides tools. The skill guides Codex to search at task start and save decisions and handoffs to Cloud. To enable that behavior, review the [published skill](https://github.com/atomicstrata/atomicmemory/blob/a5e1060c38b7dc786983988d4d66fa818a98e2de/plugins/codex/skills/atomicmemory/SKILL.md) and save its raw contents as `~/.agents/skills/atomicmemory/SKILL.md`. Create the directory if needed. If you already have that skill, compare it before replacing anything. You don't need a second MCP registration.

## 5. Verify

```bash
codex mcp get atomicmemory --json
codex
```

Check that `transport.command` is `atomicmemory-mcp`. In `transport.env`, confirm the Cloud URL, your exact user ID and `ATOMICMEMORY_SCOPE_LOCK` set to `"true"`. `transport.env_vars` should list only the key's name. If you installed the skill, type `$` in a fresh Codex session and confirm `atomicmemory` appears in the skill picker.

Check `/mcp` for `memory_search`, `memory_ingest`, `memory_package`, and `memory_list`. Use a fresh trip code in place of `C17` for each test. In a test project, ask Codex to call `memory_ingest` in `text` mode with “For test trip C17 I prefer an aisle seat.” Start a new session with the same user scope, call `memory_search` for “Which seat for test trip C17?” and check the tool result for the aisle preference.

Before using real data, [verify the new code and preference in Cloud](/integrations/overview#verify-the-cloud-user) under the user ID from `transport.env`.

## Use a memory you saved with the CLI

Use the same project and user ID you supplied to `am --scope-user`. In a new chat, ask the agent to search for your trip code. If the result is empty, [compare the two connections](/integrations/mcp#connection-reference).

## Connected Local option

To run Core on your machine instead, follow [Codex Local](/integrations/coding-agents/codex/local). Connected Local can use your Codex login for extraction; the MCP tool surface remains the same.
