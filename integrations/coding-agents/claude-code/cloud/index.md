# Claude Code Cloud

Connect Claude Code on your computer to Atomic Memory Hosted Cloud. You can save a preference in one chat and recall it in the next. You don't need Docker or a model-provider key.

Already have a Cloud project and a dedicated key? Skip to [server setup](#3-choose-one-setup).

For the first run, choose **tools only**. The [optional plugin](#plugin-with-automatic-capture) also sends data automatically. Review what it captures before enabling it.

## Choose what leaves your machine

**Tools only:** Claude sends memory requests when it calls a tool, including writes through `memory_ingest`. The scope lock stops these calls from switching users. Other project key holders can still query your user ID. Use separate projects for private memories.

Both paths need Node.js 22 or newer and `curl`. The plugin also needs `jq` and a dedicated single-person project.

## 1. Initialize Hosted Cloud

Choose a test project for verification. If the Quickstart already selected it and `am` is available in this shell, continue to step 2.

```bash
unset ATOMICMEMORY_API_KEY
export ATOMICMEMORY_API_URL=https://api.atomicstrata.ai
curl --proto '=https' --tlsv1.2 -fsSL https://get.atomicstrata.ai/install.sh | sh -s -- --init
source "$HOME/.atomicmemory/env"
```

Plain `am init` signs you in, selects a Cloud project, and stores the CLI's project credential. See the [Quickstart](/quickstart) if you want to verify an ingest and search before connecting Claude Code.

## 2. Create a host credential

Check that you selected the right project for your setup. Clear any old key before installation and save the new one-time secret in your secret manager.

```bash
unset ATOMICMEMORY_API_KEY
export ATOMICMEMORY_API_URL=https://api.atomicstrata.ai
am key create mcp
```

In your chosen setup, replace `you@company.com` with a stable, unique user ID. Clear any old agent, thread or namespace overrides from your launcher to keep [user-only scope](/sdk/concepts/scopes-and-identity).

## 3. Choose one setup

Skip [`am integrate` on Hosted Cloud](/cli#known-product-defects-am-integrate).

Before either setup, [clear old registrations](/integrations/coding-agents/claude-code/local#clear-old-registrations) in the target project. Revoke any old key stored inline.

### Tools only

Disable the plugin and remove standalone Atomic Memory hooks **before** registering the server or loading the Cloud key. Then install:

```bash
npm install -g @atomicmemory/mcp-server@0.1.6
command -v atomicmemory-mcp
```

From your project root, create a personal registration. `--scope local` means private to you in this directory; the backend is Cloud. Keep the single quotes so the shell stores the key placeholder, not the secret.

```bash
claude mcp add-json --scope local atomicmemory '{
  "command": "atomicmemory-mcp",
  "env": {
    "ATOMICMEMORY_PROVIDER": "atomicmemory",
    "ATOMICMEMORY_API_URL": "https://api.atomicstrata.ai",
    "ATOMICMEMORY_API_KEY": "${ATOMICMEMORY_API_KEY:-}",
    "ATOMICMEMORY_SCOPE_USER": "you@company.com",
    "ATOMICMEMORY_SCOPE_LOCK": "true"
  }
}'
```

## 4. Verify

Remove conflicting Local settings from Claude Code, shell profiles and IDE launchers. For the plugin, apply the [plugin settings](#plugin-with-automatic-capture) in every new shell before loading the key. Supply `ATOMICMEMORY_API_KEY` only to this project's launcher via your secret manager or the [hidden prompt](/cli#load-a-host-key-in-bash-or-zsh). Fully restart Claude Code.

```bash
claude
```

Check `/mcp` for a single connected Atomic Memory server with `memory_search`, `memory_ingest`, `memory_package`, and `memory_list`. Use a fresh trip code in place of `K47` for each test. Ask Claude to call `memory_ingest` in `text` mode with “For test trip K47 I prefer a window seat.” In a fresh session, ask it to call `memory_search` for “Which seat for test trip K47?” Confirm the window seat appears in the tool result.

Before using real data, [verify the new code and preference in Cloud](/integrations/overview#verify-the-cloud-user) under the user ID from your registration or plugin launcher.

## Use a memory you saved with the CLI

Use the same project and user ID you supplied to `am --scope-user`. In a new chat, ask the agent to search for your trip code. If the result is empty, [compare the two connections](/integrations/mcp#connection-reference).

## Plugin with automatic capture

Use a dedicated Cloud project and key for one person only. Remove the tools-only registration before switching. The plugin's lifecycle hooks contact Cloud without a separate MCP call. By default they send eligible prompts for retrieval and can upload cleaned assistant excerpts, compaction summaries, and task handoff details. Metadata can include session IDs, working directories, transcript paths, changed files, tools used, and test commands. Cleaning does not guarantee removal of secrets. MCP scope lock restricts tool arguments; it does not control hook traffic.

The [0.2.3 plugin](https://github.com/atomicstrata/atomicmemory/blob/a5e1060c38b7dc786983988d4d66fa818a98e2de/plugins/claude-code/.claude-plugin/plugin.json) bundles the skill and hooks and launches `@atomicmemory/mcp-server@^0.1.6`. Its manifest forwards the user but does not explicitly forward `ATOMICMEMORY_SCOPE_LOCK`. The export below requests the lock for MCP processes that inherit it. It cannot guarantee a lock or restrict hooks. If you require a locked user, disable the plugin and use the [tools-only registration](#tools-only). Run the install from the project root. `--scope local` limits this install to the current project for your user. It does not disable a previous user-wide installation; [check the other scopes first](/integrations/coding-agents/claude-code/local#clear-old-registrations). The marketplace installs the current plugin version. If you previously disabled it for this project, use `claude plugin enable claude-code@atomicmemory --scope local` instead of reinstalling.

```bash
claude plugin marketplace add atomicstrata/atomicmemory --sparse .claude-plugin plugins/claude-code
claude plugin install claude-code@atomicmemory --scope local
```

Save these non-secret settings in your personal Cloud launcher so they apply on every start. They reduce capture but still allow compaction summaries and qualifying task records:

```bash
export ATOMICMEMORY_API_URL=https://api.atomicstrata.ai
export ATOMICMEMORY_PROVIDER=atomicmemory
export ATOMICMEMORY_SCOPE_USER="you@company.com"
export ATOMICMEMORY_SCOPE_LOCK=true
unset ATOMICMEMORY_SCOPE_NAMESPACE ATOMICMEMORY_SCOPE_THREAD ATOMICMEMORY_SCOPE_AGENT
export ATOMICMEMORY_CAPTURE_LEVEL=minimal
export ATOMICMEMORY_PROMPT_SEARCH_ENABLED=false
export ATOMICMEMORY_SEMANTIC_PROMPTS_ENABLED=false
```

`minimal` skips Stop capture. The other levels are `balanced` (default) and `full`. The two flags disable prompt-time search and extra Stop prompts for semantic memories, respectively. Neither disables all writes.

Return to [Verify](#4-verify) after enabling the plugin.

## Connected Local option

To run Core on your machine instead, follow [Claude Code Local](/integrations/coding-agents/claude-code/local). The host features stay the same; only the backend setup and credential change.
