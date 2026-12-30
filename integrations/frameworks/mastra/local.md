# Mastra Local

Open Source support for Mastra exposes durable memory search and ingest as Mastra tools around your SDK `MemoryClient`.

## What you get

-   **Agent tools.** `memory_search` and `memory_ingest` tools created with Mastra `createTool()`.
-   **Helper functions.** `searchMemory()` and `ingestTurn()` for custom Mastra workflows.
-   **Backend-agnostic SDK path.** The adapter uses the Atomic Memory SDK provider registry through your `MemoryClient`.

## Quick start

### 1. Start Core

Follow the [Open Source quickstart](/open-source/quickstart) once. By default, `am init --local` uses OpenAI for extraction and embeddings. In a private terminal, run `am instance status --show-secrets`. Set `CORE_API_KEY` in your server environment to the local instance token. Use the instance URL if it differs from `http://127.0.0.1:17350`.

### 2. Install the adapter

```bash
npm install @atomicmemory/mastra @atomicmemory/sdk @mastra/core@^1.0.0 zod
```

### 3. Register memory tools

Use Node.js 22.13 or newer. Initialize the local client first:

```ts
import { MemoryClient } from '@atomicmemory/sdk';

const memory = new MemoryClient({
  providers: {
    atomicmemory: {
      apiUrl: 'http://127.0.0.1:17350',
      apiKey: process.env.CORE_API_KEY!,
    },
  },
});
await memory.initialize();
```

Append the [scoped tools example](/integrations/frameworks/mastra/cloud#3-register-scoped-tools) to this module. It uses the local client above. Create a separate agent for each authenticated user.

## See also

-   [SDK Overview](/sdk/overview)
-   [Vercel AI SDK integration](/integrations/frameworks/vercel-ai-sdk/local)
