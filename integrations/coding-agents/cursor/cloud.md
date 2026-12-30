# Cursor Cloud

Connect Cursor on your computer to Atomic Memory Hosted Cloud. You can save a preference in one chat and recall it in the next. You don't need Docker or a model-provider key.

Already installed `atomicmemory-mcp` and saved a dedicated project key? Skip to [server setup](#3-register-the-mcp-server).

You need Node.js 22 or newer for the published MCP server.

## 1. Get a project key

In your Cloud test project, create a dedicated [API key](/cloud/how-to/api-keys) and save it in your secret manager. Already using the [CLI](/cli) with that project? You can run `am key create cursor` instead.

Switching from Local or a custom endpoint? [Clear old settings first](/cli/environment#switch-back-to-cloud).

## 2. Install the server

```bash
npm install -g @atomicmemory/mcp-server@0.1.6
```

## 3. Register the MCP server

With `am` 0.5.0, use manual setup instead of `am integrate`. Already ran it? [Check your existing entry](/cli/reference#repair-cloud-mcp).

Merge this entry into your personal `~/.cursor/mcp.json`. Replace `you@company.com` with your stable, unique user ID. Keep the key placeholder literal. Remove any duplicate `atomicmemory` entry from the project's `.cursor/mcp.json` so it cannot override your personal settings.

```json
{
  "mcpServers": {
    "atomicmemory": {
      "type": "stdio",
      "command": "atomicmemory-mcp",
      "env": {
        "ATOMICMEMORY_API_KEY": "${env:ATOMICMEMORY_API_KEY}",
        "ATOMICMEMORY_SCOPE_USER": "you@company.com",
        "ATOMICMEMORY_SCOPE_LOCK": "true"
      }
    }
  }
}
```

Supply `ATOMICMEMORY_API_KEY` on every launch through your secret manager or the [hidden prompt](/cli#load-a-host-key-in-bash-or-zsh). Clear any old `ATOMICMEMORY_SCOPE_AGENT`, `ATOMICMEMORY_SCOPE_THREAD` and `ATOMICMEMORY_SCOPE_NAMESPACE` from Cursor's environment. If using a shell, quit Cursor and run `cursor .` there. Dock or Finder launches may miss the key. If Cursor can't find the server, set `command` to the absolute path printed by `command -v atomicmemory-mcp`.

## 4. Verify

Open **Settings → Tools & MCP** and confirm `atomicmemory` is enabled. With the Cursor CLI, you can also run:

```bash
cursor-agent mcp list
cursor-agent mcp list-tools atomicmemory
```

You should see `memory_search`, `memory_ingest`, `memory_package`, and `memory_list`. Use a fresh trip code in place of `R52` for each test. In a test project, ask Cursor to call `memory_ingest` in `text` mode with “For test trip R52 I prefer a window seat.” Open a fresh chat with the same user scope and ask it to call `memory_search` for “Which seat for test trip R52?” Check that the tool result contains the window preference.

Before using real data, [verify the new code and preference in Cloud](/integrations/overview#verify-the-cloud-user) under the `ATOMICMEMORY_SCOPE_USER` saved in your personal config.

## Optional: add the memory rule

Add the rule from [Cursor Local → Add a Cursor rule](/integrations/coding-agents/cursor/local#3-add-a-cursor-rule) to `.cursor/rules/atomicmemory.mdc`. The same rule applies to Cloud and Local.

## Use a memory you saved with the CLI

Use the same project and user ID you supplied to `am --scope-user`. In a new chat, ask the agent to search for your trip code. If the result is empty, [compare the two connections](/integrations/mcp#connection-reference).

## Connected Local option

To run Core on your machine instead, follow [Cursor Local](/integrations/coding-agents/cursor/local). Keep the same MCP server and rule; change only the backend configuration.
