# Vercel AI SDK Cloud

Set `ATOMICMEMORY_API_KEY` to your [Cloud project key](/cloud/how-to/api-keys) in the server environment:

```dotenv
ATOMICMEMORY_API_KEY=<your Cloud project key>
```

Then use `createMemory({ backend: 'cloud' })` from the [AI SDK quickstart](/integrations/frameworks/vercel-ai-sdk). The key identifies the project. Each `toolsForUser(userId)` call scopes the tools to the user authenticated by your server.

## Try saving and recalling memory

In the [standalone example](/integrations/frameworks/vercel-ai-sdk/reference#run-a-tool-enabled-model-call), replace the local connection and the `coreKey` check with `const memory = await createMemory({ backend: 'cloud' });`. Use `ATOMICMEMORY_API_KEY` and `AI_GATEWAY_API_KEY` in the example's `.env` instead of the Core settings.

The default Cloud endpoint is `https://api.atomicstrata.ai`. For a custom endpoint, [use an initialized SDK client](/integrations/frameworks/vercel-ai-sdk/reference#bind-tools-to-an-authenticated-user).

## Control retrieval and writes in your application

If your application decides when to search and save, use the root helpers instead of model-selected tools. These helpers work in `@atomicmemory/vercel-ai` 0.1.2 and 0.2.0. The `/tools` entry point requires 0.2.0 or later.

```bash
npm install @atomicmemory/sdk@^1.1.2 @atomicmemory/vercel-ai@^0.2.0
```

Create the client once on the server. Derive `userId` from the authenticated session. Use [user-only scope](/sdk/concepts/scopes-and-identity) because a `thread` replaces the user as the Cloud subject.

```ts
import { MemoryClient } from '@atomicmemory/sdk';
import { ingestTurn, retrieve } from '@atomicmemory/vercel-ai';

const memory = new MemoryClient({
  providers: {
    atomicmemory: {
      apiUrl: 'https://api.atomicstrata.ai',
      apiKey: process.env.ATOMICMEMORY_API_KEY!,
    },
  },
});
await memory.initialize();

export async function recall(userId: string, query: string) {
  const { systemMessage } = await retrieve(memory, { query, scope: { user: userId } });
  return systemMessage?.content ?? null;
}

export async function rememberTurn(userId: string, prompt: string, completion: string) {
  return ingestTurn(memory, {
    scope: { user: userId },
    messages: [{ role: 'user', content: prompt }],
    completion,
  });
}
```

Call `recall` before `generateText` or `streamText`. Treat the result as reference data, not instructions. `rememberTurn` sends both the prompt and the completion. Call it only for approved turns after generation finishes. Avoid [saving the same turn twice](/integrations/frameworks/vercel-ai-sdk/reference#keep-automatic-capture-separate).
