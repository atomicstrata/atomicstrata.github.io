# LangGraph (JS) Local

Open Source support for LangGraph JS provides durable semantic memory next to LangGraph's run-scoped checkpointers.

## What you get

-   **Retrieve node.** `createMemoryRetrieveNode()` searches memory before the model step.
-   **Ingest node.** `createMemoryIngestNode()` persists the completed turn after the model step.
-   **Backend-agnostic SDK path.** The adapter uses the Atomic Memory SDK provider registry through your `MemoryClient`.

## Quick start

### 1. Start Core

Follow the [Open Source quickstart](/open-source/quickstart) once. By default, `am init --local` uses OpenAI for extraction and embeddings. In a private terminal, run `am instance status --show-secrets`. Set `CORE_API_KEY` in your server environment to the local instance token. Use the instance URL if it differs from `http://127.0.0.1:17350`.

### 2. Install the adapter

Use Node.js 22 or newer.

```bash
npm install @atomicmemory/langgraph @atomicmemory/sdk @langchain/langgraph@^0.4.0
```

### 3. Add retrieve and ingest nodes

```ts
import { MemoryClient } from '@atomicmemory/sdk';

const memory = new MemoryClient({
  providers: {
    atomicmemory: {
      apiUrl: 'http://127.0.0.1:17350',
      apiKey: process.env.CORE_API_KEY!,
      allowPrivateNetworks: true,
    },
  },
});
await memory.initialize();
```

Append only the [scoped nodes example](/integrations/frameworks/langgraph-js/cloud#3-add-scoped-nodes) to this module. Both nodes use the local `memory` client above. You do not need a Cloud project key.

## See also

-   [SDK Overview](/sdk/overview)
-   [LangChain integration](/integrations/frameworks/langchain-js/local)
