# LangChain (JS) Local

Store memory in local Core while keeping your LangChain model provider.

## Start Core

Follow the [Open Source quickstart](/open-source/quickstart). Get the URL and token from your running instance:

```bash
am instance status --show-secrets
```

## Connect the application

Set the server environment using your instance's values. The loopback URL below is an example:

```dotenv
CORE_API_URL=http://127.0.0.1:17350
CORE_API_KEY=<your Core token>
```

In the [LangChain quickstart](/integrations/frameworks/langchain-js), replace the Cloud connection:

```ts
import { createMemory } from '@atomicmemory/langchain';

const memory = await createMemory({
  backend: 'local',
  url: process.env.CORE_API_URL ?? '',
  apiKey: process.env.CORE_API_KEY ?? '',
});
```

Use the same `memory.toolsForUser(userId)` in your agent. The Core token is separate from a Cloud project key. Configure the Core URL on the server.

If you already initialize a local SDK client, [pass it to the adapter](/integrations/frameworks/langchain-js#use-your-existing-memory-client).
