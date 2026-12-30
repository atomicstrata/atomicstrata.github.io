# Quickstart: give an assistant memory

Save a travel preference and retrieve it from a new terminal. If you prefer to start in a chat, [choose your coding agent](/integrations/mcp).

**You need:** an interactive Bash or zsh terminal on macOS or glibc Linux and an account at [memory.atomicstrata.ai](https://memory.atomicstrata.ai). No Docker required for the default Hosted Cloud path.

1.  1Install and initializeRun the installer; plain `am init` sets up Hosted Cloud.
2.  2Remember a preferenceWrite one durable fact with `am memory ingest`.
3.  3Use it laterRetrieve it and see the trace in the console.

## 1. Install and initialize

Start in a fresh shell. If you've used another backend or set scope variables, [clear old settings first](/cli/environment#switch-back-to-cloud).

```bash
curl --proto '=https' --tlsv1.2 -fsSL https://get.atomicstrata.ai/install.sh | sh -s -- --init
```

Sign in and accept **Hosted Cloud**, the default for `am init`. Complete onboarding if prompted. With one Cloud project, init selects it automatically. With several, choose a private test project. The CLI saves its own key.

If the installer updated PATH, open a new terminal or run:

```bash
source "$HOME/.atomicmemory/env"
```

Already installed `am`? Run `am init` if you need to set up a project. For a remote terminal, install [without `--init`](/cli/reference#install), then run `am init --device` and sign in on another device.

## 2. Remember a travel preference

Check `am config profile show` before writing. Use `user_001` only in a private test project. In a shared project, substitute your own unique ID throughout, including in the SDK example.

```bash
am --scope-user user_001 memory ingest "For trip K72 I prefer a window seat."
```

You don't need to export `ATOMICMEMORY_API_KEY` after init.

## 3. Retrieve it for the next task

Open a new terminal with the same profile and user ID. If your shell restores old overrides, clear them again before searching.

```bash
am --scope-user user_001 memory search "Which seat should I book for trip K72?"
```

Look for the window-seat preference in the returned memory. If extraction is still running, repeat the search before writing again. To use that preference in a new chat, [connect your agent through MCP](/integrations/mcp) with the same project and user ID.

## 4. Inspect the result

Open the console at [memory.atomicstrata.ai](https://memory.atomicstrata.ai). In the same project, open **Memories** to see the stored preference. In **Traces**, inspect how ingest handled the fact and which memories the search retrieved.

Something not working? See [Troubleshooting](/cloud/troubleshooting).

## Optional: use the same memory in an application

With Node.js 22 or later, install the SDK in your server project before loading a dedicated Cloud key from the same project's **API Keys** page.

```bash
npm install @atomicmemory/sdk@1.1.2
```

```bash
unset ATOMICMEMORY_API_KEY
printf 'Project key: '; IFS= read -rs ATOMICMEMORY_API_KEY && test "${#ATOMICMEMORY_API_KEY}" -gt 0 && export ATOMICMEMORY_API_KEY && printf '\n'
```

Paste the key at the hidden prompt. Save this as `recall.mjs`. It searches the memory you already saved with `am`. Pass `--save` only if you skipped the CLI write.

```js
import { MemoryClient } from '@atomicmemory/sdk';

const memory = new MemoryClient();
await memory.initialize();

const scope = { user: 'user_001' };
if (process.argv.includes('--save')) {
  await memory.ingest({
    mode: 'messages',
    messages: [{ role: 'user', content: 'For trip K72 I prefer a window seat.' }],
    scope,
  });
}

const page = await memory.search({
  query: 'Which seat should I book for trip K72?',
  scope,
});
console.log(page.results.map(hit => hit.memory.content));
```

```bash
node recall.mjs
unset ATOMICMEMORY_API_KEY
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
