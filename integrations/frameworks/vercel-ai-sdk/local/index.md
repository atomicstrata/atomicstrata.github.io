# Vercel AI SDK Local

Connect your server-side AI SDK application to local Core. Memory is stored by your local Core instance; if you use AI Gateway, model requests still go to the Gateway.

## Start Core

Follow the [Open Source quickstart](/open-source/quickstart) to run Core with `am init --local`.

Read the Core token from your local instance:

```bash
am instance status --show-secrets
```

A Cloud `amc_` project key is not a Core token. See [Authentication](/cloud/authentication).

## Connect the application

To run the workspace example, [install and build the workspace packages](https://github.com/atomicstrata/atomicmemory/tree/main/examples/vercel-ai-sdk#run-the-offline-example), then follow the [live example's setup](https://github.com/atomicstrata/atomicmemory/tree/main/examples/vercel-ai-sdk#run-against-local-core-and-a-real-model). Use the Core URL and token returned by `am instance status --show-secrets`:

| Workspace script variable | Value |
| --- | --- |
| `ATOMICMEMORY_BACKEND` | `local` |
| `CORE_API_URL` | Your trusted Core URL (typically `http://127.0.0.1:17350`) |
| `CORE_API_KEY` | Your Core token, not a Cloud key |
| `ATOMICMEMORY_USER_ID` | A throwaway ID, such as `demo-local-user`, reused for save and recall |
| `OPENAI_API_KEY` and `OPENAI_MODEL` | Your direct OpenAI credentials and model, not a Gateway key |

The workspace script prints the tool result and the model's final text. For a keyless example that verifies the tool results, run the [offline smoke](https://github.com/atomicstrata/atomicmemory/tree/main/examples/vercel-ai-sdk#run-the-offline-example).

## Connect from an npm installation

Use this server-side `.env` for `memory-tools.mts`, which connects to the model through Vercel AI Gateway. Set `CORE_API_URL` to the URL reported by `am instance status`; the loopback address below is an example.

```dotenv
CORE_API_URL=http://127.0.0.1:17350
CORE_API_KEY=<CORE_API_KEY from your instance>
AI_GATEWAY_API_KEY=<your Vercel AI Gateway key>
```

1.  [Install the packages](/integrations/frameworks/vercel-ai-sdk#install), then follow the [standalone walkthrough](/integrations/frameworks/vercel-ai-sdk#run-a-tool-enabled-model-call) to install `tsx` and copy `memory-tools.mts`.
2.  Run `node --env-file=.env --import tsx memory-tools.mts save`, then repeat with `recall`.

In your application, pass the authenticated server user's ID to `memory.toolsForUser()`. Do not use a namespace as a substitute for user identity.

Existing automatic retrieval and ingest helpers remain separate from the new tools. See [Keep automatic capture separate](/integrations/frameworks/vercel-ai-sdk#keep-automatic-capture-separate).

## Verify the memory operation

In the npm application example, look for the saved preference in `memory_search` output from the second process. Inspect tool results and `tool-error` parts rather than relying on the model's final answer. If search misses the fact, confirm that ingest and search used the same user, Core URL, and Core token. Do not automatically retry a write after a timeout or cancellation.

For direct SDK calls and provider configuration, see [SDK quickstart](/sdk/quickstart) and [Using the atomicmemory backend](/sdk/guides/atomicmemory-backend).
