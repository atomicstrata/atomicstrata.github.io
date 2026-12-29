# Mastra Cloud

Add managed persistent memory tools to a Mastra agent. You need Node.js 22.13 or newer; Hosted Cloud does not require Docker or a memory model-provider key.

## 1. Initialize Hosted Cloud

```bash
unset ATOMICMEMORY_API_KEY
export ATOMICMEMORY_API_URL=https://api.atomicstrata.ai
curl --proto '=https' --tlsv1.2 -fsSL https://get.atomicstrata.ai/install.sh | sh -s -- --init
source "$HOME/.atomicmemory/env"
```

## 2. Install and configure memory

```bash
npm install @atomicmemory/mastra @atomicmemory/sdk @mastra/core@^1.0.0 zod
unset ATOMICMEMORY_API_KEY
export ATOMICMEMORY_API_URL=https://api.atomicstrata.ai
am key create mastra
```

Use your secret manager to set these variables for the server process. Save the one-time key there, not in a shell command or source file.

```dotenv
ATOMICMEMORY_API_URL=https://api.atomicstrata.ai
ATOMICMEMORY_API_KEY=<your Cloud project key>
```

```ts
import { MemoryClient } from '@atomicmemory/sdk';

const memory = new MemoryClient({
  providers: {
    atomicmemory: {
      apiUrl: process.env.ATOMICMEMORY_API_URL!,
      apiKey: process.env.ATOMICMEMORY_API_KEY!,
    },
  },
  defaultProvider: 'atomicmemory',
});

await memory.initialize();
```

## 3. Register scoped tools

Append this to the same server-side TypeScript module. Use your configured Mastra model. The example model needs `OPENAI_API_KEY` for generation.

```ts
import { createMemoryTools } from '@atomicmemory/mastra';
import { Agent } from '@mastra/core/agent';

export function agentForUser(userId: string) {
  const { searchTool, ingestTool } = createMemoryTools(memory, {
    scope: { user: userId },
  });
  return new Agent({
    id: 'support',
    name: 'Support assistant',
    model: 'openai/gpt-4.1-mini',
    instructions: 'Use memory_search for context. Use memory_ingest only when asked to save a fact.',
    tools: { memory_search: searchTool, memory_ingest: ingestTool },
  });
}
```

Call `agentForUser` with the authenticated user's ID on each request. Never share the resulting agent across users. Use [user-only Cloud scope](/sdk/concepts/scopes-and-identity#atomicmemory-provider-boundaries). The tools bind the scope when created, so the model cannot change the user.

## Connected Local option

To run Core on your machine, follow [Mastra Local](/integrations/frameworks/mastra/local).
