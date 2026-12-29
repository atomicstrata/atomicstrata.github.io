# LangGraph (JS) Cloud

Add managed persistent memory beside LangGraph's run-scoped checkpointers. You need Node.js 22 or newer; Hosted Cloud does not require Docker or a memory model-provider key.

## 1. Get a project key

In your Cloud test project, create a dedicated [API key](/cloud/how-to/api-keys) and save it in your secret manager. Already using the [CLI](/cli) with that project? You can run `am key create langgraph` instead.

Switching from Local or a custom endpoint? [Clear old settings first](/cli/environment#switch-back-to-cloud).

## 2. Install and configure memory

```bash
npm install @atomicmemory/langgraph @atomicmemory/sdk @langchain/langgraph@^0.4.0
```

Use your secret manager to set this variable for the server process.

```dotenv
ATOMICMEMORY_API_KEY=<your Cloud project key>
```

```ts
import { MemoryClient } from '@atomicmemory/sdk';

const memory = new MemoryClient();
await memory.initialize();
```

## 3. Add scoped nodes

Append this to the same TypeScript module. The nodes capture `scope` when you create them. In an application, build them for the authenticated user on the server and use [user-only scope](/sdk/concepts/scopes-and-identity#atomicmemory-provider-boundaries).

```ts
import type { Message } from '@atomicmemory/sdk';
import {
  createMemoryIngestNode,
  createMemoryRetrieveNode,
} from '@atomicmemory/langgraph';

interface State {
  messages: Message[];
  finalAnswer: string;
  memoryContext?: string | null;
}

const userId = 'langgraph-test-user'; // Use a dedicated test subject.
const scope = { user: userId };
const recall = createMemoryRetrieveNode<State, Partial<State>>(memory, {
  scope,
  getQuery: (state) => {
    const query = state.messages.at(-1)?.content?.trim();
    if (!query) throw new Error('Expected a non-empty message');
    return query;
  },
  applyContext: (_state, context) => ({ memoryContext: context }),
});

const remember = createMemoryIngestNode<State, Partial<State>>(memory, {
  scope,
  getMessages: (state) => state.messages,
  getCompletion: (state) => state.finalAnswer,
});
```

Register the nodes in this order: `recall` → your model → `remember`. Start the turn with SDK `Message` values (`role` and `content`) ending in the user's question and `finalAnswer: ''`. The model can use `memoryContext` as reference material; it is `null` when nothing matches. Return the model's reply in `finalAnswer` only. The ingest node appends it to the messages for you.

## Connected Local option

To run Core on your machine, follow [LangGraph (JS) Local](/integrations/frameworks/langgraph-js/local).
