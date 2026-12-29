# LangGraph (JS) Local

Open Source support for LangGraph JS provides durable semantic memory next to LangGraph's run-scoped checkpointers.

## What you get

-   **Retrieve node.** `createMemoryRetrieveNode()` searches memory before the model step.
-   **Ingest node.** `createMemoryIngestNode()` persists the completed turn after the model step.
-   **Backend-agnostic SDK path.** The adapter uses the Atomic Memory SDK provider registry through your `MemoryClient`.

Already ran am init --local?

`am init --local` uses OpenAI for both extraction and embeddings. If you want this guide's local `transformers` embeddings (embeddings are computed locally; no embedding API calls), keep running Core with the Docker command in step 1 below. Otherwise, skip step 1 and use your `CORE_API_KEY` from `am instance status --show-secrets` instead of `local-dev-key`.

## Quick start

### 1. Start Core

Start local core first. It should be reachable at `http://127.0.0.1:17350`.

```bash
export OPENAI_API_KEY="sk-..."

docker run -d --pull always \
  --name atomicmemory-core \
  -p 127.0.0.1:17350:17350 \
  -e LLM_PROVIDER=openai \
  -e OPENAI_API_KEY=$OPENAI_API_KEY \
  -e EMBEDDING_PROVIDER=transformers \
  -e EMBEDDING_DIMENSIONS=384 \
  -v $HOME/.atomicstrata/atomicmemory-docker:/var/lib/atomicmemory/postgres \
  ghcr.io/atomicstrata/atomicmemory-core:latest
```

Important note

This quickstart uses the free local `transformers` embedding model so it can run without a separate embedding API key. For production or higher-recall use, switch core to a stronger paid embedding provider as soon as you are ready.

### 2. Install the adapter

Use Node.js 22 or newer.

```bash
npm install @atomicmemory/langgraph @atomicmemory/sdk @langchain/langgraph@^0.4.0
```

### 3. Add retrieve and ingest nodes

Set `CORE_API_KEY` in your server environment to the local instance token from `am instance status --show-secrets`, or `local-dev-key` for the Docker example above. Use your instance's loopback URL if it differs.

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
