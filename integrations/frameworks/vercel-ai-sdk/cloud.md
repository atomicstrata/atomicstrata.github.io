# Vercel AI SDK Cloud

Use a [Cloud project API key](/cloud/how-to/api-keys) to connect the same memory tools to Hosted Cloud. The key identifies the project. Bind the tools to the user ID from your authenticated server session on every request.

## Connect to your Cloud project

Follow the [quickstart for an existing AI SDK app](/integrations/frameworks/vercel-ai-sdk#add-memory-to-an-existing-model-call). For the [standalone save-and-recall walkthrough](/integrations/frameworks/vercel-ai-sdk#run-a-tool-enabled-model-call), create this server-side `.env` instead of the local Core settings:

```dotenv
ATOMICMEMORY_API_KEY=<your Cloud project key>
AI_GATEWAY_API_KEY=<your Vercel AI Gateway key>
```

In `memory-tools.mts`, keep the `createMemory` import and replace the `coreKey` check and local connection with:

```ts
const memory = await createMemory({ backend: 'cloud' });
```

Keep the rest of the walkthrough unchanged. The default Cloud URL is `https://api.atomicstrata.ai`. To use Cloud Dev or another explicitly configured environment, pass a `MemoryClient` initialized for that endpoint to `createMemory({ client })`.

Use `memory.toolsForUser(authenticatedUserId)` to expose search. Only enable ingest for a request your application authorizes by passing `{ allowWrites: true }` as the second argument.

The tools accept only user scope; they reject `thread`, `namespace`, and `agent`. In direct Cloud v1 SDK calls, a thread ID replaces the requested user subject rather than creating a separate conversation partition. See [Scopes and identity](/sdk/concepts/scopes-and-identity).

The same-project user isolation check ran against Cloud Dev: one test user saved a synthetic memory, retrieved it in a fresh process, and a second user received no results. The test used a scripted AI SDK model.
