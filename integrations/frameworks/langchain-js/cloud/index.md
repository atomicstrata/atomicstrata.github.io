# LangChain (JS) Cloud

Create a [Cloud project API key](/cloud/how-to/api-keys) and set it in your server environment:

```dotenv
ATOMICMEMORY_API_KEY=<your Cloud project key>
```

Use `createMemory({ backend: 'cloud' })` from the [LangChain quickstart](/integrations/frameworks/langchain-js). The key selects the project. The user ID passed to `toolsForUser` selects the memory subject inside that project.

Cloud uses `https://api.atomicstrata.ai`. Your LangChain model still uses its own provider configuration.

If you already initialize a Cloud client, [pass it to the adapter](/integrations/frameworks/langchain-js#use-your-existing-memory-client).
