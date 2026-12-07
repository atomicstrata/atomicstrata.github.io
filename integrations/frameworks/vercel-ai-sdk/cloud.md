# Vercel AI SDK Cloud

Set `ATOMICMEMORY_API_KEY` to your [Cloud project key](/cloud/how-to/api-keys) in the server environment:

```dotenv
ATOMICMEMORY_API_KEY=<your Cloud project key>
```

Then use `createMemory({ backend: 'cloud' })` from the [AI SDK quickstart](/integrations/frameworks/vercel-ai-sdk). The key identifies the project. Each `toolsForUser(userId)` call scopes the tools to the user authenticated by your server.

## Try saving and recalling memory

In the [standalone example](/integrations/frameworks/vercel-ai-sdk/reference#run-a-tool-enabled-model-call), replace the local connection and the `coreKey` check with `const memory = await createMemory({ backend: 'cloud' });`. Use `ATOMICMEMORY_API_KEY` and `AI_GATEWAY_API_KEY` in the example's `.env` instead of the Core settings.

The default Cloud endpoint is `https://api.atomicstrata.ai`. For a custom endpoint, [use an initialized SDK client](/integrations/frameworks/vercel-ai-sdk/reference#bind-tools-to-an-authenticated-user).
