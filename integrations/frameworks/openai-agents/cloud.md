# OpenAI Agents SDK Cloud

Add managed persistent memory to an OpenAI Agents SDK application. You need Node.js 22 or newer; Hosted Cloud does not require Docker or a separate memory model-provider key.

## 1. Initialize Hosted Cloud

```bash
unset ATOMICMEMORY_API_KEY
export ATOMICMEMORY_API_URL=https://api.atomicstrata.ai
curl --proto '=https' --tlsv1.2 -fsSL https://get.atomicstrata.ai/install.sh | sh -s -- --init
source "$HOME/.atomicmemory/env"
```

## 2. Install and configure memory

```bash
npm install @atomicmemory/openai-agents @atomicmemory/sdk @openai/agents@^0.8.5
unset ATOMICMEMORY_API_KEY
export ATOMICMEMORY_API_URL=https://api.atomicstrata.ai
am key create openai-agents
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
const userId = 'openai-agents-test-user'; // Use a dedicated test subject.
const scope = { user: userId };
```

Keep the Cloud key in server-side secrets and derive `userId` from your trusted application identity. Use [user-only Cloud scope](/sdk/concepts/scopes-and-identity#atomicmemory-provider-boundaries).

## 3. Wrap an agent run

Set `OPENAI_API_KEY` for the model call. The Atomic Memory key only authenticates the memory requests.

```ts
import { Agent, run } from '@openai/agents';
import { runWithMemory } from '@atomicmemory/openai-agents';

const agent = new Agent({
  name: 'Support assistant',
  instructions: 'Answer accurately and use durable memory when relevant.',
});

const { result, retrieved } = await runWithMemory({
  client: memory,
  scope,
  input: 'What did we decide about billing retries?',
  run: (augmentedMessages) => run(agent, [...augmentedMessages]),
});
```

For split retrieval/ingest and optional function tools, see [OpenAI Agents SDK Local](/integrations/frameworks/openai-agents/local). The same adapter APIs apply to both backends.

## Connected Local option

To run Core on your machine, follow [OpenAI Agents SDK Local](/integrations/frameworks/openai-agents/local).
