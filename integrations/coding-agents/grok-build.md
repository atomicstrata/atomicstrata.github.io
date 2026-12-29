# Grok Build

Give Grok Build persistent memory over stdio with `atomicmemory-mcp`. Hosted Cloud is the default Atomic Memory setup and does not require Docker or a model-provider key. Connected Local runs Core on your machine.

You need Node.js 22 or newer for the published MCP server.

## Hosted Cloud

### 1. Initialize Hosted Cloud

Choose a test project. If the Quickstart already selected it and `am` is available in this shell, continue to step 2.

```bash
unset ATOMICMEMORY_API_KEY
export ATOMICMEMORY_API_URL=https://api.atomicstrata.ai
curl --proto '=https' --tlsv1.2 -fsSL https://get.atomicstrata.ai/install.sh | sh -s -- --init
source "$HOME/.atomicmemory/env"
```

Plain `am init` signs you in, selects a Cloud project, and stores the CLI's project credential. See the [Quickstart](/quickstart) if you want to verify an ingest and search before connecting Grok Build.

Set the Cloud URL before you load any host key.

### 2. Install the server and create a host credential

```bash
unset ATOMICMEMORY_API_KEY
export ATOMICMEMORY_API_URL=https://api.atomicstrata.ai
npm install -g @atomicmemory/mcp-server@0.1.6
command -v atomicmemory-mcp
am key create grok
```

Save the one-time secret in your secret manager. Use this setup instead of [`am integrate` on Hosted Cloud](/cli#known-product-defects-am-integrate).

Remove stale Core credentials and any `ATOMICMEMORY_SCOPE_AGENT`, `ATOMICMEMORY_SCOPE_THREAD` or `ATOMICMEMORY_SCOPE_NAMESPACE` from shell and IDE launchers before supplying the Cloud key.

### 3. Register the MCP server

Register a user-scoped stdio server. Pass only non-secret assignments with `-e`. Keep `ATOMICMEMORY_API_KEY` out of `~/.grok/config.toml`. Replace `you@company.com` with your stable, unique user ID. If `atomicmemory` is already registered, [remove it first](#remove). Check the project's `.grok/config.toml` for conflicting settings.

```bash
grok mcp add --scope user atomicmemory \
  -e ATOMICMEMORY_PROVIDER=atomicmemory \
  -e ATOMICMEMORY_API_URL=https://api.atomicstrata.ai \
  -e ATOMICMEMORY_SCOPE_USER=you@company.com \
  -e ATOMICMEMORY_SCOPE_LOCK=true \
  -- atomicmemory-mcp
```

On every launch, load `ATOMICMEMORY_API_KEY` through your secret manager or the [hidden prompt](/cli#load-a-host-key-in-bash-or-zsh), then start Grok Build from that same shell so the server inherits the key:

```bash
export ATOMICMEMORY_API_URL=https://api.atomicstrata.ai
# Load ATOMICMEMORY_API_KEY with the hidden prompt, then:
grok
```

The server locks tool calls to the configured user. Keep `agent`, `thread` and `namespace` out of the Cloud scope. Do not pass the key with `-e`.

### 4. Verify

```bash
grok mcp list-tools atomicmemory
```

Confirm `memory_search`, `memory_ingest`, `memory_package`, and `memory_list`. Use a fresh trip code in place of `C17` for each test.

In a test project, ask Grok Build to call `memory_ingest` in `text` mode with “For test trip C17 I prefer an aisle seat.” Start a new session with the same user scope, call `memory_search` for “Which seat for test trip C17?” and check the tool result for the aisle preference.

Before using real data, [verify the new code and preference in Cloud](/integrations/overview#verify-the-cloud-user) under the user ID you registered.

## Connected Local

Quit Grok Build, remove the previous registration if present, and follow the [Connected Local quickstart](/open-source/quickstart) to run `am init --local`. Check `am instance status`. Substitute your instance URL in both commands below if it differs from the default.

```bash
unset ATOMICMEMORY_API_KEY CORE_API_KEY
export ATOMICMEMORY_API_URL=http://127.0.0.1:17350
npm install -g @atomicmemory/mcp-server@0.1.6
command -v atomicmemory-mcp
```

In a private terminal, `am instance status --show-secrets` reveals your `CORE_API_KEY`. Use this token for Local. Set the URL in the registration before loading the token: a key without a URL can select Hosted Cloud. Replace `you@company.com` with your user ID.

```bash
grok mcp add --scope user atomicmemory \
  -e ATOMICMEMORY_PROVIDER=atomicmemory \
  -e ATOMICMEMORY_API_URL=http://127.0.0.1:17350 \
  -e ATOMICMEMORY_SCOPE_USER=you@company.com \
  -e ATOMICMEMORY_SCOPE_LOCK=true \
  -- atomicmemory-mcp
```

Load the Core token with the [hidden prompt](/cli#load-a-host-key-in-bash-or-zsh) and start Grok Build from that shell so the server inherits `ATOMICMEMORY_API_KEY`. Keep the key out of config.

```bash
grok mcp list-tools atomicmemory
grok
```

Repeat the same ingest, fresh-session recall, and trip-code check used for Hosted Cloud.

## Troubleshoot

-   `atomicmemory-mcp` is missing: reinstall `@atomicmemory/mcp-server@0.1.6` and confirm `command -v atomicmemory-mcp`.
-   `grok mcp list-tools atomicmemory` fails: confirm the user-scoped registration, restart Grok Build from a shell that inherited `ATOMICMEMORY_API_KEY`, and check that the URL was set before the key.
-   Tools run as the wrong user: set a unique `ATOMICMEMORY_SCOPE_USER` and `ATOMICMEMORY_SCOPE_LOCK=true`, then start a fresh session.
-   The key appears in `~/.grok/config.toml`: remove that assignment, revoke the exposed key, create a new host credential, and load it only through the hidden prompt or your secret manager.
-   Recall misses after ingest: start a new Grok Build session with the same user scope and search again with the same trip code.

## Remove

```bash
grok mcp remove --scope user atomicmemory
```

Revoke a dedicated Cloud key if you no longer use it. Unset `ATOMICMEMORY_API_KEY` in shells that should no longer launch the server.
