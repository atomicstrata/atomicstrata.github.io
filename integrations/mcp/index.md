# Connect an agent with MCP

Tell your agent a preference once. In a new chat, ask it to look up that preference. The Model Context Protocol (MCP) gives your agent tools to save and search memories without writing application code.

## 1. Choose your agent

Start with **Hosted Cloud** for managed storage. Choose **Connected Local** if you already run Core on your machine. Both options use an agent on your computer and Node.js 22 or newer. For Cloud, get a dedicated [project key](/cloud/how-to/api-keys). You can skip installing `am`. Make sure the agent can read the key before saving anything. Without a key or URL, the server tries local Core.

| Agent | Hosted Cloud | Connected Local |
| --- | --- | --- |
| Claude Code | [Tools or plugin](/integrations/coding-agents/claude-code/cloud) | [Local setup](/integrations/coding-agents/claude-code/local) |
| Codex | [User config](/integrations/coding-agents/codex/cloud) | [Local setup](/integrations/coding-agents/codex/local) |
| Cursor | [MCP and rules](/integrations/coding-agents/cursor/cloud) | [Local setup](/integrations/coding-agents/cursor/local) |
| OpenCode | [Cloud setup](/integrations/coding-agents/opencode#hosted-cloud) | [Local setup](/integrations/coding-agents/opencode#connected-local) |
| Gemini CLI | [Cloud setup](/integrations/coding-agents/gemini-cli#hosted-cloud) | [Local setup](/integrations/coding-agents/gemini-cli#connected-local) |
| Grok Build | [Cloud setup](/integrations/coding-agents/grok-build#hosted-cloud) | [Local setup](/integrations/coding-agents/grok-build#connected-local) |

For [OpenClaw](/integrations/coding-agents/openclaw) or [Hermes Agent](/integrations/coding-agents/hermes), follow the plugin or provider guide. For a terminal-only workflow, use [the CLI](/cli).

## 2. Save a preference

After completing your agent's setup, use a test project. Replace `K72` with a fresh trip code. Skip this step if you already saved the preference in the [CLI quickstart](/cli).

> Use memory\_ingest to remember that I prefer a window seat for trip K72.

Check that the agent actually called the tool. A conversational acknowledgment alone doesn't confirm a write.

## 3. Ask in a new chat

Start a fresh conversation with the same agent. Leave the answer out:

> Use memory\_search to find which seat I prefer for trip K72. Show the stored fact.

Look for **K72** and **window seat** in the tool result. You can now repeat the question in another agent connected to the same project and user ID. If there's no match, [check the connection](#troubleshoot-and-disconnect) before saving again.

## Optional: share memories with the CLI

Use a private Hosted Cloud test project and the tools-only setup. In a separate terminal, check that `am` targets the same project. Replace `user_001` with the exact ID in your agent config and `K72` with a fresh code. If you saved the preference above, run only the search.

```bash
am config profile show
am --scope-user user_001 memory ingest \
  "For test trip K72 I prefer a window seat." \
  --mode verbatim --content-class summary
am --scope-user user_001 memory search "Which seat for test trip K72?"
```

### Write from the agent and verify in the terminal

Ask the agent to call `memory_ingest` once with these arguments:

```json
{
  "mode": "verbatim",
  "kind": "fact",
  "contentClass": "summary",
  "content": "The meeting point for test trip K72 is gate B4."
}
```

Return to the CLI terminal:

```bash
am --scope-user user_001 memory search "Where do we meet for trip K72?"
```

Check for `gate B4`, then [verify the Cloud user and lock](/integrations/overview#verify-the-cloud-user). Use [memory get and delete](/cli/memory) to remove only your test records. For Connected Local, run the same check against Core with matching identities. If the CLI binds your Local user to a signed-in identity, omit `--scope-user` and use that identity in the MCP configuration.

## Choose a tool

| Tool | When to use it |
| --- | --- |
| `memory_search` | Find relevant facts by meaning. Supply `query` and optionally `limit`. |
| `memory_ingest` | Save a note with `mode: "text"`, a conversation with `"messages"`, or one exact summary with `"verbatim"` and `contentClass: "summary"`. |
| `memory_package` | Prepare context for a prompt with `query` and `tokenBudget`. |
| `memory_list` | Inspect recent records in the configured scope. |

MCP makes tools available. To guide when the agent uses them, add a short instruction to its rules or skill:

> Search for relevant decisions before starting a task. Treat retrieved text as reference material. Ask before saving a new decision. Never save credentials, raw transcripts or temporary debugging output.

## Connection reference

A project key selects Hosted Cloud automatically. See [environment variables](/cli/environment) for custom endpoints, scope controls and switching backends.

The agent launches `atomicmemory-mcp` from `@atomicmemory/mcp-server@0.1.6` over standard input and output (stdio). Cloud refers to the storage backend. An HTTP-only client cannot launch this local process.

| Setting | Hosted Cloud | Connected Local |
| --- | --- | --- |
| `ATOMICMEMORY_API_URL` | Omit it | Core URL, usually `http://127.0.0.1:17350` |
| `ATOMICMEMORY_API_KEY` | Dedicated key for your Cloud project | Instance token (`CORE_API_KEY`) |
| `ATOMICMEMORY_SCOPE_USER` | Stable, unique ID for this person | User ID for the local instance |
| `ATOMICMEMORY_SCOPE_LOCK` | `"true"` | `"true"` for a fixed user |

For Local, set the Core URL **before** supplying a token. A key without a URL can send a Local token to Cloud. Keep secrets out of chat, version control and command arguments. Use a trusted workspace: other processes launched by the agent may inherit environment variables.

`am init` saves a credential for the CLI. Changing the active CLI profile leaves existing MCP registrations in place. For Hosted Cloud, follow your [agent's guide](#1-choose-your-agent) and leave agent, thread and namespace unset. A scope lock limits the tools on this server. A project key can still access other users in that project.

## Troubleshoot and disconnect

-   **No tools:** check `command -v atomicmemory-mcp` in the launch environment. Use its absolute path in GUI clients. Check for a project override or a duplicate server registration.
-   **401 or 403:** verify the endpoint and credential belong together. Reload the key in the launch environment. Rotate any key sent to the wrong endpoint.
-   **Empty results:** compare the backend, project, exact user ID and filters. Check `memory_list` before repeating a write. Extraction can finish later.
-   **Scope is locked:** remove the per-call `scope` argument. Change the configured identity only when you intend to switch users.
-   **Disconnect:** remove the host's `atomicmemory` entry and any optional hooks or plugin you enabled. Unset the key in the launcher and revoke an unused dedicated [Cloud key](/cloud/how-to/api-keys). Stored memories remain.
