# Vercel AI SDK Local

Store memory in local Core and keep the AI SDK model provider you already use.

## Start Core

Follow the [Open Source quickstart](/open-source/quickstart) to start Core. Get its URL and token:

```bash
am instance status --show-secrets
```

## Connect the application

Set these two server environment variables to your instance's URL and Core token:

```dotenv
CORE_API_URL=http://127.0.0.1:17350
CORE_API_KEY=<your local Core token>
```

In the [AI SDK quickstart](/integrations/frameworks/vercel-ai-sdk), replace the Cloud connection:

```ts
import { createMemory } from '@atomicmemory/vercel-ai/tools';

const memory = await createMemory({
	backend: 'local',
	url: process.env.CORE_API_URL ?? '',
	apiKey: process.env.CORE_API_KEY ?? '',
});
```

Use the same `memory.toolsForUser(userId)` in your model call. Your Core token is separate from a Cloud project key or a model provider key.

[Run the save-and-recall example](/integrations/frameworks/vercel-ai-sdk/reference#run-a-tool-enabled-model-call) · [Configure the local client](/integrations/frameworks/vercel-ai-sdk/reference#configure-a-local-backend)
