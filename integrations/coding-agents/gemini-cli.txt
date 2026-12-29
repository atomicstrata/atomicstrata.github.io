# Gemini CLI

Give Gemini CLI persistent memory through a local stdio MCP server. Choose **Hosted Cloud** (default) for managed memory or **Connected Local** to run Core on your machine. Both use the same four memory tools.

## 1. Install the MCP server

You need Gemini CLI and Node.js 22 or newer. Quit Gemini CLI and clear old credentials before installing.

Upgrading an existing Local setup

Set `ATOMICMEMORY_API_URL` to your Core URL in the active server entry before upgrading. With a key and no URL, MCP server 0.1.6 defaults to Hosted Cloud and can send your Core token there.

```bash
unset ATOMICMEMORY_API_KEY ATOMICMEMORY_API_URL CORE_API_KEY
unset ATOMICMEMORY_SCOPE_AGENT ATOMICMEMORY_SCOPE_THREAD ATOMICMEMORY_SCOPE_NAMESPACE
npm install -g @atomicmemory/mcp-server@0.1.6
command -v atomicmemory-mcp
```

## 2. Choose one backend

Configure Gemini CLI manually. `am integrate` doesn't list Gemini CLI as a supported host. Merge **one** of the following entries into your [user settings](https://geminicli.com/docs/tools/mcp-server/) at `~/.gemini/settings.json`. Preserve other servers. Resolve any conflicting `atomicmemory` entry in the project's `.gemini/settings.json` before launching.

Replace `you@company.com` with a stable, unique test user ID. Keep `${ATOMICMEMORY_API_KEY}` literal. Gemini CLI expands it at launch. Never paste the secret into JSON, a command argument, or chat.

### Hosted Cloud

Choose a disposable Cloud project during setup. If the [Quickstart](/quickstart) already selected it and `am` is in your shell, skip this first block.

```bash
unset ATOMICMEMORY_API_KEY
export ATOMICMEMORY_API_URL=https://api.atomicstrata.ai
curl --proto '=https' --tlsv1.2 -fsSL https://get.atomicstrata.ai/install.sh | sh -s -- --init
source "$HOME/.atomicmemory/env"
```

`am init` stores the CLI's own credential. Create a dedicated Gemini CLI key for the selected project and save the one-time secret in your secret manager.

```bash
unset ATOMICMEMORY_API_KEY
export ATOMICMEMORY_API_URL=https://api.atomicstrata.ai
am key create gemini-cli
```

```json
{
  "mcpServers": {
    "atomicmemory": {
      "command": "atomicmemory-mcp",
      "env": {
        "ATOMICMEMORY_PROVIDER": "atomicmemory",
        "ATOMICMEMORY_API_URL": "https://api.atomicstrata.ai",
        "ATOMICMEMORY_API_KEY": "${ATOMICMEMORY_API_KEY}",
        "ATOMICMEMORY_SCOPE_USER": "you@company.com",
        "ATOMICMEMORY_SCOPE_LOCK": "true"
      }
    }
  }
}
```

### Connected Local

Follow the [Connected Local quickstart](/open-source/quickstart) to run `am init --local` with Docker. Check `am instance status` and use your instance's loopback URL if it differs from the default below.

```json
{
  "mcpServers": {
    "atomicmemory": {
      "command": "atomicmemory-mcp",
      "env": {
        "ATOMICMEMORY_PROVIDER": "atomicmemory",
        "ATOMICMEMORY_API_URL": "http://127.0.0.1:17350",
        "ATOMICMEMORY_API_KEY": "${ATOMICMEMORY_API_KEY}",
        "ATOMICMEMORY_SCOPE_USER": "you@company.com",
        "ATOMICMEMORY_SCOPE_LOCK": "true"
      }
    }
  }
}
```

In a private terminal, use `am instance status --show-secrets` to get the `CORE_API_KEY` instance token. Supply that value as `ATOMICMEMORY_API_KEY` for Gemini CLI. The Local project's Cloud key is for console sync only.

## 3. Launch and verify recall

When switching backends, quit Gemini CLI and run `unset ATOMICMEMORY_API_KEY` before changing the URL. On each launch, check the saved URL and supply only the matching key as `ATOMICMEMORY_API_KEY` through your secret manager or the [hidden prompt](/cli#load-a-host-key-in-bash-or-zsh). Start Gemini CLI from that shell in a trusted test folder.

```bash
gemini mcp list
gemini
```

1.  Confirm `atomicmemory` is connected. In Gemini CLI, run `/mcp list` and look for `memory_search`, `memory_ingest`, `memory_package`, and `memory_list`.
2.  Use a fresh trip code in place of `G43`. Ask Gemini to call `memory_ingest` in `text` mode with “For test trip G43 I prefer a window seat.”
3.  Quit and start a **new session** with `gemini` in the same shell. Ask it to call `memory_search` for “Which seat for test trip G43?” Confirm the tool result includes both the code and the window preference.
4.  For Hosted Cloud, repeat the search in the intended project's [Playground](/cloud/how-to/playground) with the exact configured user ID. Check for the same code and preference.
5.  In the test project, ask Gemini to call `memory_search` with `{"query":"seat","scope":{"user":"different-test-user"}}`. Confirm the tool received the override and returned `scope is locked`.

The lock prevents tool calls from overriding the configured user. Anyone with a Cloud project key can still query other users in that project. Use separate projects for privacy. Before using real data on Hosted Cloud, [verify the Cloud user and lock](/integrations/overview#verify-the-cloud-user) again with your intended project and user ID.

## Troubleshooting

-   **Disconnected.** Gemini CLI requires a trusted folder for stdio. If the server is missing from `PATH`, use the absolute path from `command -v atomicmemory-mcp` as `command` and restart.
-   **Authentication fails.** Quit Gemini CLI, unset `ATOMICMEMORY_API_KEY`, check the URL and reload the matching key. For Local, check `am instance status`. Rotate any credential sent to the wrong backend or previously stored inline.
-   **Recall is empty.** Check the project and exact user ID. Clear stale agent, thread and namespace variables from the launcher and any loaded `.env` files. Keep all three out of Cloud scope, then restart Gemini CLI.

## Remove

Quit Gemini CLI and remove only the user-level registration.

```bash
unset ATOMICMEMORY_API_KEY
gemini mcp remove --scope user atomicmemory
```

Stop supplying the key to Gemini CLI. Revoke the dedicated Cloud key under [API Keys](/cloud/how-to/api-keys) if unused. Removing the server leaves stored memories and the Local Core instance intact.
