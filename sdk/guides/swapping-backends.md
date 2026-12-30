# Swapping backends

The SDK's provider architecture makes the **capability** of swapping backends real; this guide covers the operational story.

Two scenarios come up in practice: runtime swap (flip providers without restarting the app) and migration (move memories from provider A to provider B).

## Runtime swap

`MemoryClient` is initialized with a `providers` map and an optional `defaultProvider`; swapping means destroying the current client and constructing a new one. There is no live reconfigure path, by design, providers hold HTTP clients, caches, and init state, and a clean reconstruction is easier to reason about than partial rewiring.

```typescript
import { MemoryClient } from '@atomicmemory/sdk';

async function withProvider(defaultProvider: 'atomicmemory' | 'mem0') {
  const memory = new MemoryClient({
    providers: {
      atomicmemory: {
        apiUrl: 'http://localhost:17350',
        apiKey: process.env.CORE_API_KEY!,
      },
      mem0: { apiUrl: 'http://localhost:8000' },
    },
    defaultProvider,
  });
  await memory.initialize();
  return memory;
}

// Somewhere in your app
const memory = await withProvider('atomicmemory');
// ... use memory ...
// Switch:
const memory2 = await withProvider('mem0');
```

The same pattern covers any registered provider - `hindsight`, the llmwiki providers, or one you write - since selection is just the `providers` map plus `defaultProvider`.

If you have an in-flight operation on the old client, let it complete before the swap, destroying the client mid-request is not a supported path.

## Migration: moving memories between providers

Use this example only for approved content and a target that permits raw verbatim writes. It omits metadata. Mem0 and Hindsight require re-extraction instead; review a sample before migrating.

```typescript
async function migrate(
  source: MemoryClient,
  target: MemoryClient,
  scope: { user: string },
) {
  if (!target.capabilities().ingestModes.includes('verbatim')) {
    throw new Error('Target does not support verbatim migration');
  }
  let cursor: string | undefined = undefined;
  let migrated = 0;

  do {
    const page = await source.list({ scope, limit: 100, cursor });
    for (const record of page.memories) {
      await target.ingest({
        mode: 'verbatim',
        content: record.content,
        kind: record.kind,
        contentClass: 'raw', // Fail closed unless raw storage is permitted.
        scope,
        provenance: { source: 'migration' },
      });
      migrated += 1;
    }
    cursor = page.cursor;
  } while (cursor);

  console.log(`Migrated ${migrated} memories`);
}
```

## Capability gaps are real

When `source.capabilities().extensions` declares features that `target.capabilities().extensions` does not, the migration is **lossy** along those dimensions:

| Source has | Target does not | Consequence |
| --- | --- | --- |
| Versioning (version history) | Unsupported | Target holds only the latest version; history is dropped |
| Temporal (as-of timestamps) | Unsupported | Target loses the temporal metadata; queries like `searchAsOf` will not work |
| Packaging (structured context) | Unsupported | No immediate loss on migration; affects read-time behavior only |
| Custom extensions | Unsupported | Any data stored via `customExtensions` does not survive |

Always run `source.capabilities()` and `target.capabilities()` before migrating and document which dimensions will not survive. A dry-run against a sample is cheap and informative.

## Stateful caches and retries

Persist the next page cursor only after processing a complete page. Track individual source IDs separately to avoid replaying partial pages. A memory ID is not a list cursor.

## Next

-   [Capabilities](/sdk/concepts/capabilities), the runtime contract that makes gaps visible
-   [Using the atomicmemory backend](/sdk/guides/atomicmemory-backend), the production checklist that applies to the target side of migrations
