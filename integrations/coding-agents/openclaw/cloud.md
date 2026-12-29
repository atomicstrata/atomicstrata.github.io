# OpenClaw Cloud

Give OpenClaw persistent, cross-channel memory backed by Hosted Cloud. Cloud is the recommended path for the published plugin and does not require Docker or a model-provider key.

You need Node.js 22 or newer for the published plugin and MCP server.

Use a dedicated user gateway

Allow only your own accounts to contact the agent. Anyone in a shared channel or permitted to send it a DM could ask it to read or write your memories. For separate users, use separate gateway processes and Cloud projects with their own keys. `scope.user` sets the default user; it is not an authorization boundary for a shared gateway.

## 1. Initialize Hosted Cloud

Choose a test project. If the Quickstart already selected it and `am` is available in this shell, continue to step 2.

```bash
unset ATOMICMEMORY_API_KEY
export ATOMICMEMORY_API_URL=https://api.atomicstrata.ai
curl --proto '=https' --tlsv1.2 -fsSL https://get.atomicstrata.ai/install.sh | sh -s -- --init
source "$HOME/.atomicmemory/env"
```

Plain `am init` signs you in, selects a Cloud project, and stores the CLI's project credential. See the [Quickstart](/quickstart) if you want to verify an ingest and search before connecting OpenClaw.

## 2. Install the plugin

```bash
unset ATOMICMEMORY_API_KEY
openclaw plugins install @atomicmemory/openclaw-plugin@0.2.3
```

## 3. Create a host credential

```bash
unset ATOMICMEMORY_API_KEY
export ATOMICMEMORY_API_URL=https://api.atomicstrata.ai
am key create openclaw
```

Configure your service manager to inject the one-time `amc_…` secret as `ATOMICMEMORY_API_KEY` into the gateway process. For example, use a protected `EnvironmentFile` for a systemd service. Check that the service can read it before restarting. Setting or clearing a variable in a separate shell does not update a running gateway.

## 4. Point the plugin at Hosted Cloud

Merge this entry into your [OpenClaw configuration](https://docs.openclaw.ai/gateway/configuration) (`~/.openclaw/openclaw.json` by default). Keep existing plugins and settings. Leave the key placeholder literal so the gateway reads its environment. Use a stable, channel-independent `scope.user`:

```json
{
  "plugins": {
    "entries": {
      "atomicmemory": {
        "config": {
          "apiUrl": "https://api.atomicstrata.ai",
          "apiKey": "${ATOMICMEMORY_API_KEY}",
          "provider": "atomicmemory",
          "scope": { "user": "you@company.com" }
        }
      }
    }
  }
}
```

Use user-only scope for Cloud. Once the gateway has the key in its environment, restart it to load the plugin and its settings:

```bash
openclaw gateway restart
```

## 5. Verify

Confirm the agent exposes `memory_search`, `memory_ingest`, `memory_package`, and `memory_list`. Replace `O26` with a fresh code. In one private channel, save “For test trip O26 I prefer a window seat.” Search for that trip from another private channel on the same personal gateway. Check the preference in the result and [in Cloud](/integrations/overview#verify-the-cloud-user) under your configured `scope.user`.

## Connected Local option

To run Core on your machine instead, override `apiUrl` / `apiKey` to loopback and follow [OpenClaw Local](/integrations/coding-agents/openclaw/local). The memory tools and skill behavior stay the same.
