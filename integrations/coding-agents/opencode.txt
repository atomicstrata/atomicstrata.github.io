# OpenCode

Give OpenCode persistent memory with a local stdio MCP server. The server runs on your machine for both Hosted Cloud and Connected Local. You need Node.js 22 or newer. If you already use Local, keep the Core URL set before upgrading. Install the server before supplying credentials:

```bash
npm install -g @atomicmemory/mcp-server@0.1.6
```

## 1. Choose one backend

Before switching backends, close OpenCode, run `unset ATOMICMEMORY_API_KEY` and remove stale credentials from shell and IDE launchers. Disable any Atomic Memory hooks that still target the previous backend.

### Hosted Cloud

With `am` 0.5.0, use manual setup instead of `am integrate`. Already ran it? [Check your existing entry](/cli/reference#repair-cloud-mcp).

In your Cloud test project, create a dedicated [API key](/cloud/how-to/api-keys) and save it in your secret manager. Already using the [CLI](/cli) with that project? You can run `am key create opencode` instead.

Switching from Local or a custom endpoint? [Clear old settings first](/cli/environment#switch-back-to-cloud).

### Connected Local

Complete the [Connected Local quickstart](/open-source/quickstart) with `am init --local`. Set the Core URL in every launcher:

```bash
unset ATOMICMEMORY_API_KEY
export ATOMICMEMORY_API_URL=http://127.0.0.1:17350
```

In a private terminal, `am instance status --show-secrets` reveals the instance's `CORE_API_KEY`. Save that value in your secret manager. Keep the output out of chat, logs and screenshots.

warning

A key with a missing or empty URL can select Hosted Cloud. Set the loopback URL in both OpenCode and the launcher **before** loading a Core token.

## 2. Configure OpenCode

This guide uses the OpenCode V2 layout, with servers under `mcp.servers`. Check `opencode --version` first.

Merge the following [MCP server](https://opencode.ai/docs/mcp-servers/) into your [user config](https://opencode.ai/docs/config/) at `~/.config/opencode/opencode.json` or `opencode.jsonc`. Preserve other servers and replace any existing `atomicmemory` entry. Check for project overrides before opening a workspace with a key.

Replace `you@company.com` with a stable, unique test user ID. For **Connected Local**, add `"ATOMICMEMORY_API_URL": "http://127.0.0.1:17350",` as the first line inside `environment` before saving. Leave the key reference exactly as shown.

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "atomicmemory": {
        "type": "local",
        "command": ["atomicmemory-mcp"],
        "environment": {
          "ATOMICMEMORY_API_KEY": "{env:ATOMICMEMORY_API_KEY}",
          "ATOMICMEMORY_SCOPE_USER": "you@company.com",
          "ATOMICMEMORY_SCOPE_LOCK": "true"
        }
      }
    }
  }
}
```

OpenCode adds `environment` to the inherited process environment. Use only trusted workspaces and servers. Clear inherited `ATOMICMEMORY_SCOPE_AGENT`, `ATOMICMEMORY_SCOPE_THREAD` and `ATOMICMEMORY_SCOPE_NAMESPACE`. The lock restricts tool calls to the configured user. A Cloud project key can still access other users in that project. Use separate projects for privacy.

## 3. Launch and verify recall

On each launch, use a secret manager or the [hidden prompt](/cli#load-a-host-key-in-bash-or-zsh) to set `ATOMICMEMORY_API_KEY` to the Cloud project key or the exact Local `CORE_API_KEY` value. Never paste a secret into JSON or a command line. From that shell, start a [private OpenCode server](https://opencode.ai/docs/cli/):

```bash
opencode --standalone
```

Check `/mcps` for a connected `atomicmemory` server. Ask OpenCode to find `memory_ingest`, `memory_search`, `memory_package` and `memory_list`.

1.  Choose a fresh trip code in place of `C17`. Ask OpenCode to call `memory_ingest` in `text` mode with “For test trip C17 I prefer an aisle seat.”
2.  Start a **new session** with the same backend and user. Ask OpenCode to call `memory_search` for “Which seat for test trip C17?” Confirm the tool result includes the code and the aisle preference.
3.  Test `memory_search` with `{"query":"seat","scope":{"user":"different-test-user"}}`. Inspect the submitted arguments and expect `scope is locked`. An empty result does not verify the lock.

For Cloud, [verify the fact under the exact user ID in Playground](/integrations/overview#verify-the-cloud-user) before using real data.

## Troubleshoot

-   **Server disconnected:** Check `node --version` and `command -v atomicmemory-mcp` in the launch shell. If needed, use the absolute path in the command array.
-   **Authentication failed:** An unset environment reference becomes an empty string. Check the URL and reload the matching key without printing it. For Local, check Core health with `am instance status`. If a token reached the wrong endpoint, revoke it before retrying.
-   **Recall is empty:** Check the project, exact user ID and inherited scope variables. Remove duplicate registrations and repeat with a fresh code.

## Remove

Close the private server, delete only `mcp.servers.atomicmemory` from your config and run `unset ATOMICMEMORY_API_KEY`. Remove the launcher settings you added and revoke any dedicated [Cloud key](/cloud/how-to/api-keys). Confirm `atomicmemory` is absent from `/mcps` on the next launch. Disconnecting OpenCode leaves stored memories intact.
