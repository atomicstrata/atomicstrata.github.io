# Quickstart: give an assistant memory

Save a travel preference and retrieve it from a new terminal. If you prefer to start in a chat, [choose your coding agent](/integrations/mcp).

**You need:** macOS or Linux and an account at [memory.atomicstrata.ai](https://memory.atomicstrata.ai). No Docker required for the default Hosted Cloud path.

1.  1Install and initializeRun the installer; plain `am init` sets up Hosted Cloud.
2.  2Remember a preferenceWrite one durable fact with `am memory ingest`.
3.  3Use it laterRetrieve it and see the trace in the console.

## 1. Install and initialize

```bash
unset ATOMICMEMORY_API_KEY ATOMICMEMORY_API_KEY_FORCE
export ATOMICMEMORY_API_URL=https://api.atomicstrata.ai
curl --proto '=https' --tlsv1.2 -fsSL https://get.atomicstrata.ai/install.sh | sh -s -- --init
```

Plain `am init` defaults to **Hosted Cloud**: browser sign-in, Cloud project selection, and a per-installation API key saved in your local profile. No Docker or OpenAI key is required.

If the installer updated PATH, open a new terminal or run:

```bash
source "$HOME/.atomicmemory/env"
```

Already installed `am`? Run `am init --cloud` and choose a test project. On a machine without a browser, use `am init --cloud --device`.

## 2. Remember a travel preference

```bash
am --scope-user user_001 memory ingest "For trip K72 I prefer a window seat."
```

The CLI uses the stored project API key — you do not need to export `ATOMICMEMORY_API_KEY` after init-managed setup. Use `user_001` only in a private test project. In a shared project, substitute a unique ID throughout.

## 3. Retrieve it for the next task

```bash
am --scope-user user_001 memory search "Which seat should I book for trip K72?"
```

Look for the window-seat preference in the returned memory. If extraction is still running, repeat the search before writing again. To use that preference in a new chat, [connect your agent through MCP](/integrations/mcp) with the same project and user ID.

## 4. Inspect the result

Open the console at [memory.atomicstrata.ai](https://memory.atomicstrata.ai). Under **Memories** you see the stored content; under **Traces** you see the ingest and the search, each with its call type, timing, and reconciliation decision.

Something not working? See [Troubleshooting](/cloud/troubleshooting).

## Optional: use the same memory in an application

To wire memory into a Node.js app instead of the CLI, install the client and pass an API key explicitly:

```bash
npm install @atomicmemory/sdk
```

```bash
export ATOMICMEMORY_API_URL=https://api.atomicstrata.ai
printf 'Project key: '; IFS= read -rs ATOMICMEMORY_API_KEY && export ATOMICMEMORY_API_KEY
```

In Bash or zsh, paste a dedicated project key from **API Keys** at the hidden prompt. The SDK needs its own credentials. Skip the ingest below if you already saved the preference with `am`.

```typescript
import { MemoryClient } from '@atomicmemory/sdk';

const memory = new MemoryClient({
  providers: {
    atomicmemory: {
      apiUrl: process.env.ATOMICMEMORY_API_URL,
      apiKey: process.env.ATOMICMEMORY_API_KEY,
    },
  },
});

await memory.ingest({
  messages: [{ role: 'user', content: 'For trip K72 I prefer a window seat.' }],
  scope: { user: 'user_001' },
});

const results = await memory.search({
  query: 'Which seat should I book for trip K72?',
  scope: { user: 'user_001' },
});
```

The `scope` says who this memory belongs to. Derive it from your signed-in user on the server. Anyone with the project key can request other user IDs.

## What you just built

You completed the smallest durable-memory loop: write a preference, retrieve it for a later request, and inspect the operations that made it happen. Next, see how scopes, corrections, and version history keep that loop safe in a real application: [How memory works](/how-memory-works).

## Next steps

-   [Memory commands](/cli/memory) — list, inspect, package, and delete test memories
-   [How memory works](/how-memory-works) — scopes, corrections, provenance, and lifecycle
-   [Developer Console](/cloud/console) — traces, usage, and API keys
-   [Authentication](/cloud/authentication) — which credential goes where
-   [Integrations](/integrations/overview) — manual MCP wiring for agent hosts
-   [Open Source Quickstart](/open-source/quickstart) — run Core locally with `am init --local`
-   [Switch Hosted Cloud and Connected Local](/cloud/faq/switch-cli-profiles) — keep both profiles; switch default vs one-off
